---
name: advisor-strategy-skill
description: >-
  Advisor strategy: a cheaper, faster model does the work and consults a
  stronger model only at the hard moments: planning, being stuck, risky
  steps, the final check. In Claude Code it uses the read-only `advisor`
  subagent (Opus) from a Sonnet or Haiku session; in your own app it sets up
  the Claude API advisor tool (executor Sonnet 5.5 or Haiku 5.5, advisor
  Opus 5.5) with working Python code, valid model pairs, cost rules and how
  to measure whether it pays. Use when the user says "advisor strategy",
  "advisor tool", "executor and advisor", "consult Opus", "cheap model with
  a smart model on call", "second opinion from a stronger model", "cut cost
  but keep quality", or asks to pair two Claude models.
argument-hint: "[claude-code | api] [task]"
---

# advisor-strategy-skill

Most steps of a task are routine; a few decide whether it succeeds. The
advisor strategy runs the routine steps on a cheap model (the **executor**)
and spends a strong model (the **advisor**) only on the few. The advisor
writes little: a plan, a verdict, a correction. The executor writes the
rest.

`${CLAUDE_SKILL_DIR}` is this skill's folder.

- `references/api.md`: the Claude API advisor tool in full: request shape,
  model pairs, reading the result, multi-turn rules, errors, Managed Agents.
- `scripts/advisor_demo.py`: runnable Python executor + advisor loop.
- `../../agents/advisor.md`: the Claude Code `advisor` subagent (Opus,
  read-only).

Pick the mode from what the user is doing: working in this session →
**Claude Code mode**. Building or changing an app that calls Claude →
**API mode**. If unclear, ask once.

## Claude Code mode

Invoking this skill is the user's permission to consult the `advisor`
subagent during the task.

**Check the session model first.** The strategy only pays when the advisor
is stronger than the executor. If this session already runs on Opus or a
stronger model, tell the user in one line that consulting Opus adds cost
and little else, and suggest `/model sonnet` (or haiku) for the session.

**When to consult** (at most 3 times per task unless the user raises it):

1. **Plan**: before a change that touches more than about three files, a
   design choice with lasting effects, or an unfamiliar codebase.
2. **Stuck**: after two attempts at the same failure have not worked.
3. **Risky step**: before anything hard to undo (migrations, deletes,
   force pushes, publishing, money).
4. **Final check**: before calling a hard task done, when tests can't fully
   prove it.

Don't consult for routine edits, lookups, formatting or anything a test
already settles. A consult costs a cold start of a stronger model.

**How to consult.** Call the Agent tool with `subagent_type: "advisor"`,
foreground (`run_in_background: false`), with a brief that stands alone:

```
Goal: <what the user asked, one line>
State: <what's done, branch, key files with paths>
Tried: <attempts and the exact error, if stuck>
Question: <one specific question>
Constraints: <user's rules, what must not change>
```

Then act on the answer. If it conflicts with the user's instructions, the
user wins; if it conflicts with what you see in the code, check again and
say which you followed. Tell the user in one line when you consulted and
what changed because of it. Never paste the whole advisor reply.

## API mode

Read `references/api.md` before writing code. The short version:

- Beta endpoint `client.beta.messages.create(...)` with
  `betas=["advisor-tool-2026-03-01"]` and the tool
  `{"type": "advisor_20260301", "name": "advisor", "model": "claude-opus-5-5"}`.
- Executor = request `model`: default `claude-sonnet-5-5`; `claude-haiku-5-5`
  for high-volume, checkable work. The advisor must be at least as capable
  (pairs table in the reference; a bad pair is a 400).
- Opus 5.5 / Sonnet 5.5 / Haiku 5.5 advisors return **encrypted** advice
  (`advisor_redacted_result`): you can't read it, only send it back. Switch
  on `block.content.type`, never read `.text` blindly.
- Append the full `response.content` back into `messages` every turn.
- Bound it: `max_uses` (consults per request), `max_tokens` (advisor
  output per consult), `caching` set once per conversation.
- Sonnet 5.5 and Opus 5.5 executors reject forced `tool_choice`; say in
  the system prompt when to call the advisor.
- Include refusal fallbacks by default (`server-side-fallback-2026-07-01`,
  `fallbacks: "default"`) and tell the user they're on.

Start from `scripts/advisor_demo.py`:

```bash
pip install anthropic
ant auth login          # or set ANTHROPIC_API_KEY
python3 "${CLAUDE_SKILL_DIR}/scripts/advisor_demo.py" "Plan a zero-downtime migration that splits the users table"
python3 "${CLAUDE_SKILL_DIR}/scripts/advisor_demo.py" --executor claude-haiku-5-5 --max-uses 2 "..."
```

It prints the answer, each consult (or that the advice was encrypted), and
token usage split by executor and advisor.

## Does it pay? Measure before adopting

Published measurements are mixed, so treat the advisor as a hypothesis:

- It pays when the gap between the two models is wide AND the executor
  actually consults on the hard cases. The consult rate is fragile:
  lowering the executor's effort can drop it to almost zero, and then the
  pair scores below the executor alone.
- On Anthropic's coding benchmark, the flagship pairing landed about on
  the executor's own effort curve: the advisor bought roughly what more
  effort did.
- Compare at least three setups on 20 to 50 real tasks with a pass/fail
  check: executor alone (two effort levels), executor + advisor, and the
  advisor model alone at `low`/`medium` effort. Report pass rate, cost per
  **completed** task, and consults per task. Get the user's OK before
  running anything billed; `/claude-api build-eval` helps build the set.
- Keep the advisor only if it beats the cheapest setup that reaches the
  same pass rate.

## Don't

- Don't pair a model with an advisor weaker than or equal to itself for
  "a second opinion"; it costs and adds nothing.
- Don't change or remove the advisor tool mid-conversation; start a new
  conversation (the reference says why).
- Don't let the advisor run tools that change things. It advises; the
  executor acts.
