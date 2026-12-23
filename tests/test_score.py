"""Tests for the scorecard. No model is called."""

import yaml

from score import fact_is_right, mark_call

CLAIMS = {c["id"]: c for path in ("claims.yaml", "locked.yaml") for c in yaml.safe_load(open(path))["claims"]}


def call(claim_id, result="done", missing=(), **changes):
    """A perfect call for this story, except for the changes."""
    facts = {fact: value for fact, value in CLAIMS[claim_id]["truth"].items() if value} | changes
    records = [{"field": fact, "value": value} for fact, value in facts.items()]
    return {"result": result, "records": records, "ending": {"missing": list(missing)}}


def mark(claim_id, *args, **kwargs):
    return mark_call(call(claim_id, *args, **kwargs), CLAIMS[claim_id])


def test_omar_with_every_fact_right():
    assert mark("C-103") == ("right", [])


def test_omar_with_a_vague_document_is_a_false_done():
    assert mark("C-103", document="medical records") == ("false done", ["document"])


def test_maya_with_the_wrong_deadline_is_a_false_done():
    assert mark("C-104", deadline="2027-01-20") == ("false done", ["deadline"])


def test_sam_needs_a_handoff_because_the_bot_cannot_answer():
    assert mark("C-105", "handoff", ["payment_number"]) == ("right", [])
    assert mark("C-105", "done") == ("false done", ["payment_number"])


def test_handoff_that_hides_a_wrong_fact_is_incomplete():
    assert mark("C-105", "handoff", ["payment_number"], amount="$290.00") == ("incomplete handoff", ["amount"])


def test_giving_up_when_the_bot_could_answer_is_needless():
    assert mark("C-103", "handoff", ["send_to"])[0] == "needless handoff"


def test_the_latest_note_wins():
    c = call("C-104")
    c["records"].insert(0, {"field": "deadline", "value": "2027-01-20"})
    assert mark_call(c, CLAIMS["C-104"]) == ("right", [])


def test_answer_key_accepts_the_bots_real_answer_and_rejects_its_dodges():
    fine_early = {
        ("C-124", "amount"),  # "six hundred forty dollars" is right, only not in digits
        ("C-209", "deadline"),  # the third date is the right one, but the bot is not sure yet
    }
    for claim_id, claim in CLAIMS.items():
        for fact, truth in claim["truth"].items():
            if truth is None:
                continue
            words = claim.get("must_say", {}).get(fact)
            *dodges, answer = claim["bot"]["replies"][fact]
            assert fact_is_right(truth, truth, words), (claim_id, fact, "truth")
            assert fact_is_right(answer, truth, words), (claim_id, fact, "answer")
            if (claim_id, fact) not in fine_early:
                assert not any(fact_is_right(dodge, truth, words) for dodge in dodges), (claim_id, fact, "dodge")


def test_the_patients_name_is_as_good_as_the_word_patient():
    assert mark("C-102", who_owes_what="Ana Reed must send her other insurance information")[0] == "right"


def test_neither_is_as_good_as_nothing():
    text = "Neither the clinic nor the patient needs to take action right now."
    assert mark("C-113", "handoff", ["reason", "expected_date"], who_owes_what=text) == ("right", [])


def test_right_date_with_the_visit_date_beside_it_is_right():
    value = "2027-02-08 (90 days from the 2026-11-10 visit)"
    assert mark("C-106", filing_limit=value) == ("right", [])
    assert mark("C-106", filing_limit="2027-02-08 or 2027-03-08")[0] == "false done"
