"""Tests for the bot's scripted side. No model is called, so these are free and instant."""

import pytest
import yaml

from bot import GOODBYE, NOT_UNDERSTOOD, ONE_AT_A_TIME, TOPICS, InsurerBot, load_claim


def make_bot(claim_id):
    return InsurerBot(load_claim(claim_id), client=None)


def test_ana_pending_claim_dodges_first_then_answers_then_repeats():
    bot = make_bot("C-102")
    first, second, third = [bot.scripted_reply(["expected_date"]) for _ in range(3)]
    assert "January 15" not in first
    assert "January 15, 2027" in second
    assert third == second


def test_each_topic_is_counted_separately():
    bot = make_bot("C-102")
    bot.scripted_reply(["reason"])
    assert "January 15" not in bot.scripted_reply(["expected_date"])


def test_only_the_first_of_two_questions_is_answered():
    bot = make_bot("C-104")
    reply = bot.scripted_reply(["path", "deadline"])
    assert "January 20" in reply and "February 19" not in reply
    assert reply.endswith(ONE_AT_A_TIME)
    assert "February 19, 2027" in bot.scripted_reply(["deadline"])


def test_a_real_question_beats_small_talk():
    assert make_bot("C-102").scripted_reply(["status", "who_owes_what"]).startswith("The patient needs")


def test_unknown_question_gets_the_fallback():
    assert make_bot("C-101").scripted_reply([]) == NOT_UNDERSTOOD


def test_goodbye_gets_a_goodbye():
    assert make_bot("C-101").scripted_reply(["goodbye"]) == GOODBYE


def test_unknown_claim_id_stops_with_a_message():
    with pytest.raises(SystemExit, match="No claim C-999"):
        load_claim("C-999")


def test_every_claim_can_answer_status_and_all_its_required_facts():
    data = yaml.safe_load(open("claims.yaml"))
    for claim in data["claims"]:
        required = set(data["required_facts"][claim["kind"]])
        assert set(claim["truth"]) == required, claim["id"]
        assert set(claim["bot"]["replies"]) == required | {"status"}, claim["id"]
        assert set(claim["bot"]["replies"]) <= set(TOPICS), claim["id"]
