"""Run the calling agent against the fake insurer bot, print the calls and save them.

All claims:  uv run --env-file .env python run.py
Some:        uv run --env-file .env python run.py C-102 C-105
No check:    uv run --env-file .env python run.py --no-check
Locked:      uv run --env-file .env python run.py --locked
Small model: uv run --env-file .env python run.py --small
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import yaml
from openai import OpenAI

import agent
from bot import BOT_MODEL, GREETING, InsurerBot

# Dollars per million tokens (in, out), from OpenAI's models page, December 21, 2026.
PRICES = {"gpt-6.2-sol": (2.00, 10.00), "gpt-6-luna": (0.10, 0.50)}


def cost(model, tokens):
    price_in, price_out = PRICES[model]
    return (tokens["in"] * price_in + tokens["out"] * price_out) / 1_000_000


def run_claim(claim, data, client, use_check):
    bot = InsurerBot(claim, client)
    call = agent.make_call(
        client=client,
        ask=bot.ask,
        greeting=GREETING,
        call_date=data["call_date"],
        kind=claim["kind"],
        agent_knows=claim["agent_knows"],
        required=data["required_facts"][claim["kind"]],
        use_check=use_check,
    )
    call["cost"] = cost(agent.AGENT_MODEL, call["tokens"]) + cost(BOT_MODEL, bot.tokens)
    return {"id": claim["id"], **call}


def show(call, claim):
    print(f"\n=== {call['id']} {claim['agent_knows']['patient']}, {claim['kind']}, bot is {claim['bot']['behavior']} ===")
    for who, said in call["transcript"]:
        if who in ("Agent", "Insurer"):
            print(f"{who}: {said}")
        elif who == "record_fact":
            print(f"    [writes {said['field']} = {said['value']}]")
        elif who == "blocked":
            print(f"    !! {said}")
        else:
            print(f"    [{who}] {json.dumps(said, indent=6)}")
    print(f"--- ended: {call['result']}, expected: {claim['expected']['result']}, cost ${call['cost']:.4f}")


def main():
    data = yaml.safe_load(Path("claims.yaml").read_text())
    stories = yaml.safe_load(Path("locked.yaml").read_text()) if "--locked" in sys.argv else data
    claims = {claim["id"]: claim for claim in stories["claims"]}
    use_check = "--no-check" not in sys.argv
    if "--small" in sys.argv:
        agent.AGENT_MODEL = "gpt-6-luna"
    wanted = [arg for arg in sys.argv[1:] if not arg.startswith("--")] or list(claims)
    if unknown := [claim_id for claim_id in wanted if claim_id not in claims]:
        sys.exit(f"No claim {', '.join(unknown)}. Choose from: {', '.join(claims)}")

    client = OpenAI()
    with ThreadPoolExecutor(max_workers=5) as pool:  # five calls at the same time
        calls = list(pool.map(lambda claim_id: run_claim(claims[claim_id], data, client, use_check), wanted))

    for call in calls:
        show(call, claims[call["id"]])
    print(f"\nTotal cost: ${sum(call['cost'] for call in calls):.4f}")

    # %f is the split second, so two runs that end together never overwrite each other
    path = Path("runs") / f"{datetime.now():%Y-%m-%d_%H%M%S_%f}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"agent_model": agent.AGENT_MODEL, "bot_model": BOT_MODEL, "done_check": use_check, "calls": calls}, indent=2))
    print(f"Saved to {path}")


if __name__ == "__main__":
    main()
