"""Scorecard. Compares each finished call with the hidden truth. Plain code, no AI.

Marks the run files you name:  uv run python score.py runs/2026-12-23_143001.json
"""

import json
import re
import sys
from collections import Counter

import yaml

from check import dates_in, plain


def fact_is_right(value, truth, must_say, visit_date=None):
    """Compare one saved fact with the answer key."""
    if must_say:  # words: every must-have must be there, "a|b" means either one
        return all(re.search(rf"\b({words})\b", plain(value)) for words in must_say)
    if dates_in(truth):
        # The visit date may be mentioned too, like "90 days from the visit".
        return [date for date in dates_in(value) if date != visit_date] == dates_in(truth)
    numbers = lambda text: set(re.findall(r"\d+", text)) - {"00"}  # $920 and $920.00 are the same
    return numbers(value) == numbers(truth)


def mark_call(call, claim):
    """Return the mark for one call and the facts that were wrong or missing."""
    saved = {record["field"]: record["value"] for record in call["records"]}  # the latest note wins
    must_say = claim.get("must_say", {})
    can_get = {fact: truth for fact, truth in claim["truth"].items() if truth is not None}
    cannot_get = set(claim["truth"]) - set(can_get)
    wrong = [
        fact for fact, truth in can_get.items()
        if fact not in saved or not fact_is_right(saved[fact], truth, must_say.get(fact), claim["agent_knows"]["visit_date"])
    ]

    if call["result"] == "done":
        problems = wrong + sorted(cannot_get)
        return ("false done" if problems else "right"), problems
    if call["result"] == "handoff":
        if not cannot_get:
            return "needless handoff", call["ending"]["missing"]
        problems = wrong + sorted(cannot_get - set(call["ending"]["missing"]))
        return ("incomplete handoff" if problems else "right"), problems
    return "never ended", []


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: uv run python score.py runs/<file>.json ...")
    with open("claims.yaml") as f:
        claims = {claim["id"]: claim for claim in yaml.safe_load(f)["claims"]}

    marks = {}  # one count for each model, with and without the check
    for path in sys.argv[1:]:
        with open(path) as f:
            run = json.load(f)
        group = f"{run['agent_model']}, check {'on' if run.get('done_check') else 'off'}"
        for call in run["calls"]:
            mark, problems = mark_call(call, claims[call["id"]])
            marks.setdefault(group, Counter())[mark] += 1
            if mark != "right":
                print(f"{group}: {call['id']} {claims[call['id']]['agent_knows']['patient']}: {mark} ({', '.join(problems)})")

    for group, counts in sorted(marks.items()):
        print(f"\n{group}: {counts['right']} of {counts.total()} right")
        for mark, count in counts.most_common():
            print(f"  {mark}: {count}")


if __name__ == "__main__":
    main()
