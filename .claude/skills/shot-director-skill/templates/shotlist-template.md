# Shot list format

Write only the shot list itself, no template notes. The linter reads the
tables, so keep the column names (English or the Chinese aliases in
brackets) and the `scene.shot` numbering.

```markdown
# {Title}: shot list

Runtime target: {90 s} · Aspect: {16:9} · For: {crew | storyboard | ai}

## Visual rule
- Camera: {e.g. locked off and slow until scene 4, handheld after the betrayal}
- Lenses: {e.g. 24 / 35 / 50 / 85 mm spherical}
- Light and palette: {e.g. low-key, warm practicals vs cold window light}
- Motif: {e.g. the cracked mirror reframes her in every scene she lies}

## Scene 1 - INT. KITCHEN - NIGHT
Story: {whose scene, what they want, what changes}
Floor plan: {Emma at the sink (north), Leo in the doorway (south). Axis Emma-Leo. Camera stays east = side A.}

| # | Size | Angle | Lens | Move | Side | Subject / action | Purpose | Dur | Cut | Notes |
|---|------|-------|------|------|------|------------------|---------|-----|-----|-------|
| 1.1 | WS | eye | 24mm | static | A | Emma washes a cup, Leo appears in the doorway behind her | geography, intrusion | 5 | cut on action | Emma: grey cardigan, cup in right hand |
| 1.2 | MCU | eye | 50mm | slow push | A | Emma stops scrubbing, doesn't turn | she knows he's there | 3 | eyeline | |
| 1.3 | OTS | eye | 50mm | static | A | Over Emma's shoulder to Leo, holding the letter | reveal the letter | 4 | cut | Leo looks frame left |
| 1.4 | INS | high | 85mm | static | A | The letter, her name on it | read the name | 2 | match cut | rack focus letter to Leo |

## Scene 2 - ...
```

Column notes:

- **#** [镜号]: `scene.shot`. Inserts added later: `1.3a`.
- **Size** [景别]: EWS, WS, FS, MWS, MS, MCU, CU, ECU, plus INS (insert),
  OTS (over the shoulder), 2S (two-shot), POV. See `references/grammar.md`.
- **Angle** [角度]: eye, low, high, overhead, ground, dutch.
- **Lens** [焦距]: focal length in full-frame mm (or wide / normal / tele).
- **Move** [运动]: static, pan, tilt, push, pull, dolly, track, crane,
  handheld, gimbal, zoom, whip, orbit; add speed.
- **Side** [轴侧]: which side of the axis the camera is on (A or B), `line`
  for a shot on the axis, `cross` for a shot that visibly moves across it,
  `-` for inserts that don't show the axis.
- **Dur** [时长]: seconds, a number.
- **Cut** [转场]: how this shot hands over to the next.
- **Notes** [备注]: continuity, focus, sound, VFX. For `--for ai`, put the
  prompt in a numbered list under each scene's table instead.

For **crew**, add after all scenes a `## Schedule by setup` list: shots
grouped by camera position and lens so each setup is lit once.
