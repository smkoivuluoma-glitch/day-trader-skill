---
name: shot-director-skill
description: >-
  Shot Director. Turns a script, scene, beat list or plain idea into a shot
  list a crew, a storyboard artist or an AI video model can follow: every
  shot's size, angle, lens, movement, framing, blocking, light, sound,
  duration and the cut into the next, with coverage planned and screen
  direction kept. Checks the list with a linter (missing fields, runtime vs
  target, jump cuts, axis crossings, repeated framings) and can write one
  generation prompt per shot. Use when the user says "shot list", "break this
  into shots", "storyboard this", "how should I shoot this", "camera angles",
  "coverage", "direct this scene", "blocking", "shot director", "AI video
  prompts for each shot", or hands over a script from scriptwriter-skill.
argument-hint: "[script file, scene number or idea] [--runtime 60s] [--for crew|storyboard|ai]"
---

# shot-director-skill

A script says what happens. The shot list says what the audience sees, in
what order, from where, for how long. Every shot has one job; if you can't
name it, cut the shot.

`${CLAUDE_SKILL_DIR}` is this skill's folder.

- `references/grammar.md`: shot sizes, angles, lenses, movement, composition,
  light, transitions, continuity rules, and coverage patterns by scene type.
- `templates/shotlist-template.md`: the output format.
- `scripts/lint_shots.py`: checks a finished shot list.

## Inputs

Read whatever exists before asking anything:

- A script in `script/` (scriptwriter-skill writes `## 场景 N - INT./EXT. 地点 - 时间`
  headings and a `主要角色` block; also accept English `INT. KITCHEN - NIGHT`
  sluglines or prose). Character looks in that block become the continuity
  notes for every shot they appear in.
- Earlier shot lists in `shots/` for the series' visual rules (palette, lens
  set, recurring framings). Keep them unless the user asks for a change.

Ask only what changes the plan, in one message, with defaults stated:
target runtime (default: one shot per 3 to 5 seconds of screen time, about a
page a minute), aspect ratio (default 16:9; 9:16 for Reels/TikTok/Shorts),
and who it's for: **crew** (live action, adds setups and gear), **storyboard**
(adds frame descriptions an artist can draw), **ai** (adds one prompt per
shot for a video model). Answer in the script's language.

## Method

1. **Read for story.** For each scene write one line: whose scene it is,
   what they want, what changes. Mark the beats (scriptwriter's `关键 Beats`
   list if present). The turn of the scene gets the tightest shot.
2. **Pick a visual rule for the piece.** Lens family, camera style (locked
   off, handheld, gimbal), palette and contrast, and one motif that
   repeats. Write it at the top of the list. Change it only on purpose
   (e.g. go handheld when control is lost).
3. **Floor plan each scene.** Place characters and camera; draw the axis
   (the line between the two people talking or along the direction of
   travel). Write which side camera stays on.
4. **Plan coverage.** Use the patterns in `grammar.md`: establish, then
   move in as tension rises; save the closest shot for the moment that
   matters. Dialogue gets a master, two singles, and inserts; action gets
   wides for geography and tights for impact.
5. **Write the shots.** One row per shot, numbered `scene.shot` (`3.4`),
   with all the fields in the template. Duration in seconds. Each shot gets
   a **purpose** in a few words ("reveal the letter", "her reaction").
6. **Plan the cuts.** Say how each shot ends and the next begins: cut on
   action, match cut, eyeline, sound bridge (J/L cut), or a transition
   with a reason.
7. **Lint and fix.** Save to `shots/<episode or slug>.md` and run:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/lint_shots.py" shots/ep01.md --runtime 90
   ```

   Fix every error; fix warnings unless the shot list explains why (a
   deliberate jump cut, an intentional axis cross with a neutral shot).
8. **Deliver.** The table, the scene floor plans as short text, the
   schedule view (shots grouped by setup) for **crew**, frame
   descriptions for **storyboard**, prompts for **ai**. Then a three-line
   summary: shot count, runtime, the one decision a director would argue
   about.

## Rules

- Motivate every move. The camera moves because a character moves, a
  reveal needs it, or the feeling changes. No move "for energy".
- Size follows emotion: wider is observation, closer is intimacy or
  pressure. Don't jump to an extreme close-up before the scene has earned it.
- Keep screen direction. Someone exiting frame left enters the next shot
  from frame right. Crossing the axis needs a shot on the line, a visible
  move across it, or a cutaway.
- Cut between shots that differ by at least one size step AND about 30
  degrees of angle, or it reads as a jump cut.
- Eyelines match: in singles, A looks frame right, B looks frame left, at
  matching heights and sizes.
- Hold long enough to read: about 2 s for a simple insert, 3 to 5 s for a
  reaction, longer for wides with detail. Vertical social video: hook
  within the first 1.5 s, change framing every 1 to 3 s.
- Name what's in focus when it matters ("rack focus to the door").
- Keep the character's look identical shot to shot: clothes, props, hair,
  wounds, which hand holds the cup. Write it in Continuity.

## AI video prompts (`--for ai`)

One prompt per shot, under ~80 words, in this order: shot size and angle,
lens, camera movement and speed, subject with their fixed description
copied from the character block word for word, action within the shot's
duration (one action per shot), setting, light and time of day, palette,
style. Avoid cuts inside one prompt; generate shot by shot and keep a
reference image per character for consistency. Don't name real actors,
directors' trademark looks, or copyrighted characters; describe the look
instead.

## Don't

- Don't invent plot. If the script is thin, add shots, not story, and flag
  gaps in one line.
- Don't output gear lists for storyboard or ai jobs.
- Don't recreate shots from a specific existing film shot for shot.
