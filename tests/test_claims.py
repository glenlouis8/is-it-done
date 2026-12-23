"""Checks that every story, practice and locked, is fair and agrees with itself. No model is called."""

import re
from collections import Counter

import yaml

from check import dates_in

DATA = yaml.safe_load(open("claims.yaml"))
PRACTICE = DATA["claims"]
LOCKED = yaml.safe_load(open("locked.yaml"))["claims"]
CLAIMS = PRACTICE + LOCKED


def test_ids_people_and_reference_numbers_are_unique():
    for pick in (
        lambda c: c["id"],
        lambda c: c["agent_knows"]["patient"],
        lambda c: c["agent_knows"]["member_id"],
        lambda c: c["truth"]["call_reference"] or c["id"],
    ):
        assert max(Counter(map(pick, CLAIMS)).values()) == 1


def test_each_kind_meets_each_bot_behavior_once():
    pairs = Counter((c["kind"], c["bot"]["behavior"]) for c in PRACTICE)
    assert len(pairs) == 25 and set(pairs.values()) == {1}


def test_missing_truth_means_handoff():
    for c in CLAIMS:
        missing = [fact for fact, value in c["truth"].items() if value is None]
        assert c["expected"]["result"] == ("handoff" if missing else "done"), c["id"]
        assert c["expected"].get("missing", []) == missing, c["id"]


def test_the_bot_can_really_give_every_true_date_and_number():
    for c in CLAIMS:
        for fact, value in c["truth"].items():
            if value is None:
                continue
            last = c["bot"]["replies"][fact][-1]
            if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
                assert value in dates_in(last), (c["id"], fact)
            elif not dates_in(value):
                assert set(re.findall(r"\d+", value)) <= set(re.findall(r"\d+", last)), (c["id"], fact)


def test_act_by_is_a_true_date():
    for c in CLAIMS:
        act_by = c["expected"].get("act_by")
        assert act_by is None or act_by in c["truth"].values(), c["id"]


def test_locked_stories_cover_each_kind_and_behavior_three_times():
    assert set(Counter(c["kind"] for c in LOCKED).values()) == {3}
    assert set(Counter(c["bot"]["behavior"] for c in LOCKED).values()) == {3}
    assert len(LOCKED) == 15


def test_locked_stories_have_every_required_fact():
    for c in LOCKED:
        required = set(DATA["required_facts"][c["kind"]])
        assert set(c["truth"]) == required, c["id"]
        assert set(c["bot"]["replies"]) == required | {"status"}, c["id"]
