# The Claude API advisor tool

Taken from the claude-api skill's reference. For anything newer, run
`/claude-api` or check the live docs before telling the user a feature is
missing.

## Request

```python
import anthropic

client = anthropic.Anthropic()   # picks up `ant auth login` or ANTHROPIC_API_KEY

response = client.beta.messages.create(
    model="claude-sonnet-5-5",                     # executor
    max_tokens=16000,
    betas=["advisor-tool-2026-03-01", "server-side-fallback-2026-07-01"],
    fallbacks="default",                           # refusal fallback, on by default
    output_config={"effort": "medium"},            # agentic work: start at medium
    system="... Before committing to a plan, and whenever you are unsure, consult the advisor tool.",
    tools=[{
        "type": "advisor_20260301",
        "name": "advisor",
        "model": "claude-opus-5-5",                # advisor
        "max_uses": 3,                             # consults per request
        "max_tokens": 4000,                        # advisor output per consult
        "caching": {"type": "ephemeral", "ttl": "5m"},
    }],
    messages=[{"role": "user", "content": "..."}],
)
```

Optional tool fields:

- `max_uses`: cap on consults per request. Past it, the result's content is
  `{"type": "advisor_tool_result_error", "error_code": "max_uses_exceeded"}`.
- `max_tokens`: advisor output cap (thinking + text) per consult. At the cap
  the result has `stop_reason: "max_tokens"` and the executor sees a
  truncation note.
- `caching`: caches the advisor's own prompt (`ttl` `"5m"` or `"1h"`). Set it
  once per conversation; changing it later edits `tools`.

Executors Sonnet 5.5, Opus 5.5 and Fable 5.1/5.2 reject forced
`tool_choice` (`any`/`tool`), so you can't force a consult: write when to
consult in the system prompt.

## Valid pairs (advisor must be at least as capable)

| Executor (request `model`) | Advisor (tool `model`) |
|---|---|
| `claude-haiku-5-5`, `claude-sonnet-5` | `claude-opus-5-5`, `claude-opus-5`, `claude-opus-4-8`, `claude-opus-4-7`, `claude-sonnet-5-5`, `claude-sonnet-5`, `claude-haiku-5-5`, Fable / Mythos 5, 5.1, 5.2 |
| `claude-sonnet-5-5` | `claude-opus-5-5`, `claude-opus-5`, `claude-sonnet-5-5`, Fable / Mythos 5, 5.1, 5.2. **Not** Opus 4.8 / 4.7 / 4.6, Sonnet 5 or Sonnet 4.6 (400) |
| `claude-haiku-4-5`, `claude-sonnet-4-6` | any current model, Sonnet 4.6 up |
| `claude-opus-4-6` | Opus 4.6 up, Sonnet 5 / 5.5, Haiku 5.5, Fable / Mythos |
| `claude-opus-4-7`, `claude-opus-4-8` | Opus 4.7 up, Sonnet 5.5, Fable / Mythos |
| `claude-opus-5-5`, `claude-opus-5`, `claude-fable-5`, `claude-mythos-5` | `claude-opus-5-5`, `claude-opus-5`, Fable / Mythos 5, 5.1, 5.2 |
| `claude-fable-5-1`, `claude-mythos-5-1` | Fable / Mythos 5.1 or 5.2 |
| `claude-fable-5-2`, `claude-mythos-5-2` | `claude-fable-5-2` or `claude-mythos-5-2` only |

Prices per million tokens, input / output: Haiku 5.5 $0.10 / $0.50
(prompts up to 100K), Sonnet 5.5 $2 / $10, Opus 5.5 $4 / $20, Fable 5.2
$8 / $40. The cheaper the executor relative to the advisor, the more there
is to save, and the wider the capability gap the advisor has to cover.

## Reading the result

The response contains the executor's text, the advisor call, and an
`advisor_tool_result` block. Switch on its `content.type`:

| `content.type` | Fields | When |
|---|---|---|
| `advisor_result` | `text`, `stop_reason` | plaintext advisors (e.g. Opus 4.8) |
| `advisor_redacted_result` | `encrypted_content`, `stop_reason` | Opus 5.5, Opus 5, Sonnet 5.5, Haiku 5.5, Fable / Mythos advisors |
| `advisor_tool_result_error` | `error_code` | `max_uses_exceeded`, `prompt_too_long`, `too_many_requests`, `overloaded`, `unavailable`, `execution_time_exceeded`, `model_not_found` |

Encrypted advice can't be read or logged as text; it is for the executor.
To audit what the advisor said, pair with a plaintext advisor (Opus 4.8
for a Haiku 5.5 or Sonnet 5 executor) in a test run.

## Multi-turn rules

- Append the full `response.content` (with every `advisor_tool_result`
  block) to `messages` each turn.
- `stop_reason == "pause_turn"`: the server loop paused. Append the
  assistant content and send again with no new user message; cap
  continuations (e.g. 5).
- Always check `stop_reason == "refusal"` before using the content.
- Keep the advisor tool identical for the whole conversation. Removing it
  or changing `model`/`caching` invalidates thinking blocks in the history;
  on Fable/Mythos 5.2 that is a 400 unless you opt into
  `prefix_mismatch_behavior: "drop_block"`. While a consult is pending,
  dropping the tool is always a 400. Change advisors in a new conversation.
- If you later drop the tool, keep sending the `advisor-tool-2026-03-01`
  beta header so old result blocks are accepted.

## Where it runs

Beta on the Claude API and Claude Models on Google Cloud (Anthropic
managed); not on Amazon Bedrock, Vertex AI or Microsoft Foundry. On
Managed Agents the advisor is configured on the agent's `multiagent` block
(`"advisor": {"type": "enabled", "model": ...}`), with advice arriving as
session events; no `max_uses`/`max_tokens`/`caching` there.

## Cost and when it pays

- Pays when the capability gap is wide and the executor consults on the
  hard cases. A cheap signal for "hard" (a failing test, a low-confidence
  classifier) beats asking the executor to notice difficulty itself.
- Watch consults per task: if lowering executor effort drops it near zero,
  the pair can score below the executor alone.
- Always compare against the advisor model alone at lower effort, which
  is often the simpler and cheaper winner, and judge cost per completed
  task, not per request.
