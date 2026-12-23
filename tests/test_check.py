"""Tests for the done check. No model is called."""

import pytest

from check import check_dates, check_fact, check_finish, date_in_quote, insurer_said, numbers_match

SAID = ["Thank you for calling.", "We paid $920.00.", "We expect to finish it by January 15, 2027."]


def test_real_quote_is_accepted():
    assert check_fact({"value": "$920.00", "quote": "We paid $920.00."}, SAID) is None


def test_part_of_a_sentence_is_accepted():
    assert insurer_said("by January 15, 2027", SAID)


def test_capitals_and_punctuation_do_not_matter():
    assert insurer_said("“we paid $920.00”", SAID)


def test_made_up_quote_is_blocked():
    assert "Blocked" in check_fact({"value": "784193", "quote": "The EFT number is 784193."}, SAID)


def test_empty_quote_is_blocked():
    assert "Blocked" in check_fact({"value": "$920.00", "quote": " ... "}, SAID)


def test_half_a_number_is_blocked():
    assert not insurer_said("January 1", SAID)


def test_words_joined_from_two_answers_are_blocked():
    assert not insurer_said("We paid $920.00. We expect to finish", SAID)


def test_same_number_matches():
    assert numbers_match("$920", "We paid $920.00.")


def test_different_number_does_not_match():
    assert not numbers_match("$500", "We paid $920.00.")


@pytest.mark.parametrize("said", [
    "January 5, 2027", "January 5th, 2027", "Jan 5, 2027", "5 January 2027",
    "01/05/2027", "1/5/2027", "1/05/27", "2027-01-05",
])
def test_same_date_in_any_style_matches(said):
    assert date_in_quote("2027-01-05", f"Ready by {said}.")


@pytest.mark.parametrize("said", [
    "January 6, 2027", "January 15, 2027", "February 5, 2027", "January 5, 2028",
    "01/15/2027", "11/5/2027", "05/01/2027", "soon",
])
def test_different_date_does_not_match(said):
    assert not date_in_quote("2027-01-05", f"Ready by {said}.")


def test_wrong_number_with_a_real_quote_is_blocked():
    assert "number" in check_fact({"value": "$500", "quote": "We paid $920.00."}, SAID)


def test_right_date_is_accepted_and_wrong_date_is_blocked():
    quote = "We expect to finish it by January 15, 2027."
    assert check_fact({"value": "2027-01-15", "quote": quote}, SAID) is None
    assert "full date" in check_fact({"value": "2027-02-15", "quote": quote}, SAID)


def test_date_without_a_year_is_blocked():
    said = ["Ready by January 15 this year."]
    assert "with the year" in check_fact({"value": "2027-01-15", "quote": said[0]}, said)


def test_value_in_words_is_accepted():
    said = ["The claim is on hold for review."]
    assert check_fact({"value": "on hold", "quote": said[0]}, said) is None


def test_finish_is_blocked_while_facts_are_missing():
    problem = check_finish(["document", "send_to"], [{"field": "document"}])
    assert "send_to" in problem and "document" not in problem


def test_finish_is_accepted_with_every_fact():
    assert check_finish(["document", "send_to"], [{"field": "send_to"}, {"field": "document"}]) is None


FEB, JAN = "You have until February 19, 2027.", "You have until January 20, 2027."


def deadline(date):
    return [{"field": "deadline", "value": date}]


@pytest.mark.parametrize("date", ["2027-02-19", "2027-01-20"])
def test_clashing_dates_block_until_the_insurer_settles_it(date):
    assert "different dates" in check_dates(deadline(date), [FEB, JAN], [])


def test_settled_date_is_accepted_and_the_other_is_not():
    said = [FEB, JAN, "The correct deadline is February 19, 2027."]
    assert check_dates(deadline("2027-02-19"), said, []) is None
    assert "Blocked" in check_dates(deadline("2027-01-20"), said, [])


def test_one_date_said_twice_is_no_clash():
    assert check_dates(deadline("2027-02-19"), [FEB, "By 2/19/2027."], []) is None


def test_visit_date_is_no_clash():
    said = ["We need the notes from the October 20, 2026 visit.", FEB]
    assert check_dates(deadline("2027-02-19"), said, ["2026-10-20"]) is None


@pytest.mark.parametrize("value", ["unknown", "???", "no idea", ""])
def test_a_non_answer_with_a_real_quote_is_blocked(value):
    problem = check_fact({"value": value, "quote": "Thank you for calling."}, SAID)
    assert "does not come from that quote" in problem


def test_an_answer_in_other_words_is_accepted():
    said = ["It was denied as a duplicate of another X-ray on the same day."]
    assert check_fact({"value": "duplicate X-ray", "quote": said[0]}, said) is None


@pytest.mark.parametrize("value", ["$1,200.00", "$1,200", "1200"])
def test_big_number_matches_with_or_without_the_comma(value):
    assert numbers_match(value, "We paid $1,200.00.")


@pytest.mark.parametrize("value, quote", [("$200", "We paid $1,200.00."), ("$20", "We paid $920.20.")])
def test_part_of_a_big_number_does_not_match(value, quote):
    assert not numbers_match(value, quote)


def test_wrong_month_in_words_is_blocked():
    quote = "We expect to finish it by January 15, 2027."
    assert check_fact({"value": "January 15, 2027", "quote": quote}, SAID) is None
    assert "full date" in check_fact({"value": "February 15, 2027", "quote": quote}, SAID)
