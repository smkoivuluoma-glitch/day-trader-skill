#!/usr/bin/env python3
"""Executor + advisor on the Claude API advisor tool (beta).

A cheaper executor model answers the task and consults a stronger advisor
model at the hard points. Prints the answer, each consult, and token usage.

    pip install anthropic
    ant auth login   # or set ANTHROPIC_API_KEY
    python3 advisor_demo.py "Plan a zero-downtime migration that splits the users table"
    python3 advisor_demo.py --executor claude-haiku-5-5 --max-uses 2 --chat
"""
import argparse
import sys

import anthropic

BETAS = ["advisor-tool-2026-03-01", "server-side-fallback-2026-07-01"]
SYSTEM = (
    "You are the executor. Do the task yourself. You have an advisor tool backed by a "
    "stronger model. Consult it before you commit to a plan for anything non-trivial, "
    "when you are unsure between options, and to check a risky conclusion. Do not consult "
    "it for routine steps. Ask it one specific question with the context it needs."
)
MAX_CONTINUATIONS = 5


def advisor_tool(model, max_uses, max_tokens):
    return {
        "type": "advisor_20260301",
        "name": "advisor",
        "model": model,
        "max_uses": max_uses,
        "max_tokens": max_tokens,
        # Set once per conversation; changing it later invalidates thinking blocks.
        "caching": {"type": "ephemeral", "ttl": "5m"},
    }


def call(client, args, messages):
    """One turn, resuming pause_turn so the server loop can finish."""
    for _ in range(MAX_CONTINUATIONS + 1):
        resp = client.beta.messages.create(
            model=args.executor,
            max_tokens=16000,
            betas=BETAS,
            fallbacks="default",  # refusal fallback; remove only if the user declines
            output_config={"effort": args.effort},
            system=SYSTEM,
            tools=[advisor_tool(args.advisor, args.max_uses, args.advisor_max_tokens)],
            messages=messages,
        )
        # Keep every block, advisor results included, for the next request.
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason != "pause_turn":
            return resp
    return resp


def report(resp):
    consults = 0
    for block in resp.content:
        if block.type == "advisor_tool_result":
            consults += 1
            c = block.content
            if c.type == "advisor_result":
                print(f"\n[advisor #{consults}, plaintext]\n{c.text}\n")
            elif c.type == "advisor_redacted_result":
                print(f"[advisor #{consults}: encrypted advice passed to the executor "
                      f"({len(c.encrypted_content)} bytes), stop_reason={c.stop_reason}]")
            elif c.type == "advisor_tool_result_error":
                print(f"[advisor #{consults} failed: {c.error_code}]")
        elif block.type == "fallback":
            print(f"[{block.from_.model} declined; {block.to.model} continued]")
    if resp.stop_reason == "refusal":
        cat = getattr(resp.stop_details, "category", None) if resp.stop_details else None
        print(f"[refused by the whole fallback chain, category={cat}]")
        return
    text = "\n".join(b.text.strip() for b in resp.content if b.type == "text")
    print("\n" + text.strip())
    u = resp.usage
    print(f"\n--- served by {resp.model} | consults {consults} | stop {resp.stop_reason} | "
          f"input {u.input_tokens} (cache read {u.cache_read_input_tokens or 0}) | "
          f"output {u.output_tokens}")
    for it in getattr(u, "iterations", None) or []:
        print(f"    {it.type}: in {getattr(it, 'input_tokens', '?')} "
              f"out {getattr(it, 'output_tokens', '?')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task", nargs="?", help="the task; omit with --chat to type it")
    ap.add_argument("--executor", default="claude-sonnet-5-5")
    ap.add_argument("--advisor", default="claude-opus-5-5")
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-uses", type=int, default=3, help="consults per request")
    ap.add_argument("--advisor-max-tokens", type=int, default=4000)
    ap.add_argument("--chat", action="store_true", help="keep the conversation going")
    args = ap.parse_args()

    client = anthropic.Anthropic()
    messages = []
    task = args.task
    while True:
        if not task:
            if not args.chat:
                ap.error("give a task or use --chat")
            try:
                task = input("\nyou> ").strip()
            except EOFError:
                return
            if not task:
                return
        messages.append({"role": "user", "content": task})
        try:
            report(call(client, args, messages))
        except anthropic.BadRequestError as e:
            sys.exit(f"400: {e.message}\n(check the executor/advisor pair in references/api.md)")
        except anthropic.AuthenticationError:
            sys.exit("No credentials: run `ant auth login` or set ANTHROPIC_API_KEY.")
        except anthropic.RateLimitError as e:
            sys.exit(f"Rate limited: {e.message}")
        except anthropic.APIStatusError as e:
            sys.exit(f"API error {e.status_code}: {e.message}")
        except anthropic.APIConnectionError as e:
            sys.exit(f"Connection failed: {e}")
        if not args.chat:
            return
        task = None


if __name__ == "__main__":
    main()
