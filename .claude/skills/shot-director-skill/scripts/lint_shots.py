#!/usr/bin/env python3
"""Lint a shot list written in the shot-director-skill table format.

Usage: lint_shots.py FILE.md [--runtime SECONDS] [--vertical] [--json]

Errors: missing fields, bad numbering, non-numeric duration, runtime off by
more than 25%. Warnings: likely jump cuts, axis crossings without a bridge,
long holds, the same framing too often, runtime off by more than 10%.
Exit code 1 if there are errors.
"""
import argparse
import json
import re
import sys

ALIASES = {
    "#": "num", "no": "num", "shot": "num", "镜号": "num",
    "size": "size", "景别": "size",
    "angle": "angle", "角度": "angle",
    "lens": "lens", "焦距": "lens", "镜头": "lens",
    "move": "move", "movement": "move", "运动": "move",
    "side": "side", "轴侧": "side",
    "subject / action": "subject", "subject": "subject", "action": "subject", "内容": "subject",
    "purpose": "purpose", "目的": "purpose",
    "dur": "dur", "duration": "dur", "时长": "dur",
    "cut": "cut", "transition": "cut", "转场": "cut",
    "notes": "notes", "备注": "notes",
}
REQUIRED = ["num", "size", "angle", "lens", "move", "subject", "purpose", "dur", "cut"]
# Size ladder for jump-cut checks; framings off the ladder are skipped.
LADDER = {"EWS": 0, "ELS": 0, "WS": 1, "LS": 1, "FS": 2, "MWS": 3, "MLS": 3,
          "MS": 4, "MCU": 5, "CU": 6, "ECU": 7, "XCU": 7}
SIZE_ALIASES = {"大远景": "EWS", "远景": "WS", "全景": "FS", "中远景": "MWS", "中景": "MS",
                "中近景": "MCU", "近景": "MCU", "特写": "CU", "大特写": "ECU"}
NUM_RE = re.compile(r"^\d+\.\d+[a-z]?$")
SCENE_RE = re.compile(r"^#{2,3}\s*(scene|场景)\s*(\d+)", re.I)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text):
    shots, cols, scene = [], None, None
    for i, line in enumerate(text.splitlines(), 1):
        m = SCENE_RE.match(line.strip())
        if m:
            scene, cols = m.group(2), None
            continue
        if not line.strip().startswith("|"):
            cols = None if line.strip() == "" and cols is None else cols
            continue
        row = cells(line)
        if all(re.fullmatch(r":?-{2,}:?", c) for c in row if c):
            continue
        keys = [ALIASES.get(c.lower()) for c in row]
        if "num" in keys and "size" in keys:
            cols = keys
            continue
        if cols:
            rec = {k: (row[j] if j < len(row) else "") for j, k in enumerate(cols) if k}
            rec["line"], rec["scene"] = i, scene
            shots.append(rec)
    return shots


def size_key(s):
    s = s.strip()
    s = SIZE_ALIASES.get(s, s.upper())
    return s.split()[0] if s else ""


def lint(shots, runtime=None, vertical=False):
    errors, warns = [], []
    if not shots:
        return ["no shot tables found (need a header row with # and Size)"], [], {}
    total = 0.0
    seen = set()
    for s in shots:
        where = f"line {s['line']} shot {s.get('num', '?')}"
        for k in REQUIRED:
            if not s.get(k, "").strip():
                errors.append(f"{where}: missing {k}")
        n = s.get("num", "")
        if n and not NUM_RE.match(n):
            errors.append(f"{where}: number should be scene.shot like 3.4")
        elif n in seen:
            errors.append(f"{where}: duplicate shot number")
        seen.add(n)
        if n and s["scene"] and NUM_RE.match(n) and n.split(".")[0] != s["scene"]:
            warns.append(f"{where}: number doesn't match scene {s['scene']}")
        try:
            d = float(re.sub(r"[^\d.]", "", s.get("dur", "")) or "x")
            s["_dur"] = d
            total += d
            longtake = re.search(r"oner|long take|长镜头", s.get("move", "") + s.get("notes", ""), re.I)
            if d > (6 if vertical else 20) and not longtake:
                warns.append(f"{where}: {d:g}s hold; mark it a long take or split it")
            if d < 1:
                warns.append(f"{where}: under 1s barely reads")
        except ValueError:
            errors.append(f"{where}: duration is not a number of seconds")

    for a, b in zip(shots, shots[1:]):
        if a["scene"] != b["scene"]:
            continue
        where = f"shots {a.get('num')} -> {b.get('num')}"
        sa, sb = size_key(a.get("size", "")), size_key(b.get("size", ""))
        same_frame = (sa == sb and a.get("angle", "").lower() == b.get("angle", "").lower()
                      and a.get("lens", "") == b.get("lens", ""))
        if same_frame and sa and not re.search(r"jump|跳切", a.get("cut", ""), re.I):
            warns.append(f"{where}: same size, angle and lens; reads as a jump cut "
                         f"unless the subject changes (say 'jump cut' in Cut if deliberate)")
        elif sa in LADDER and sb in LADDER and abs(LADDER[sa] - LADDER[sb]) == 0 \
                and a.get("angle", "").lower() == b.get("angle", "").lower() \
                and a.get("subject", "")[:12] == b.get("subject", "")[:12]:
            warns.append(f"{where}: same subject at the same size; change size or ~30 deg of angle")
        side_a, side_b = a.get("side", "").strip().upper(), b.get("side", "").strip().upper()
        if side_a in ("A", "B") and side_b in ("A", "B") and side_a != side_b \
                and not re.search(r"cross|neutral|越轴|中性", a.get("cut", "") + b.get("notes", ""), re.I):
            warns.append(f"{where}: camera jumps from side {side_a} to {side_b} of the axis "
                         f"with no line/cross shot or cutaway between")

    by_scene = {}
    for s in shots:
        by_scene.setdefault(s["scene"], []).append(size_key(s.get("size", "")))
    for sc, sizes in by_scene.items():
        if len(sizes) >= 6:
            top = max(set(sizes), key=sizes.count)
            if sizes.count(top) / len(sizes) > 0.6:
                warns.append(f"scene {sc}: {sizes.count(top)} of {len(sizes)} shots are {top}; vary the coverage")
        if sizes and sizes[0] in ("CU", "ECU", "MCU") and len(sizes) > 3 \
                and not any(x in ("EWS", "WS", "FS", "MWS") for x in sizes):
            warns.append(f"scene {sc}: no wide shot anywhere; the viewer never sees the geography")

    if runtime:
        off = abs(total - runtime) / runtime
        msg = f"runtime {total:g}s vs target {runtime:g}s ({off:.0%} off)"
        if off > 0.25:
            errors.append(msg)
        elif off > 0.10:
            warns.append(msg)
    stats = {"shots": len(shots), "scenes": len(by_scene), "runtime_s": round(total, 1),
             "avg_shot_s": round(total / len(shots), 2) if shots else 0}
    return errors, warns, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--runtime", type=float, help="target runtime in seconds")
    ap.add_argument("--vertical", action="store_true", help="9:16 social pacing")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    with open(a.file, encoding="utf-8") as f:
        errors, warns, stats = lint(parse(f.read()), a.runtime, a.vertical)
    if a.json:
        print(json.dumps({"errors": errors, "warnings": warns, "stats": stats}, ensure_ascii=False, indent=2))
    else:
        if stats:
            print(f"{stats['shots']} shots, {stats['scenes']} scenes, {stats['runtime_s']:g}s, "
                  f"average shot {stats['avg_shot_s']:g}s")
        for e in errors:
            print("ERROR  " + e)
        for w in warns:
            print("WARN   " + w)
        if not errors and not warns:
            print("clean")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
