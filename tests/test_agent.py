"""Tests for the agent's call loop, using a fake model that follows a script. Free and instant."""

import json
from types import SimpleNamespace

from agent import make_call

NEXT = {"who": "clinic", "what": "recheck", "by": "2027-01-15"}


def say(text):
    return SimpleNamespace(output=[SimpleNamespace(type="message")], output_text=text)


def use(name, **args):
    item = SimpleNamespace(type="function_call", name=name, arguments=json.dumps(args), call_id="1")
    return SimpleNamespace(output=[item], output_text="")


class FakeClient:
    def __init__(self, *steps):
        self.steps = list(steps)
        self.requests = []
        self.responses = self

    def create(self, **request):
        self.requests.append(request)
        step = self.steps.pop(0)
        step.usage = SimpleNamespace(input_tokens=1, output_tokens=1)
        return step


def run(client, ask=lambda text: ("By January 15, 2027.", []), use_check=True):
    return make_call(client, ask, "Hello", "2026-12-21", "pending", {"patient": "Ana Reed"}, ["expected_date"], use_check)


def test_agent_asks_saves_and_finishes():
    fact = {"field": "expected_date", "value": "2027-01-15", "quote": "By January 15, 2027."}
    call = run(FakeClient(say("When?"), use("record_fact", **fact), use("finish", next_action=NEXT)))
    assert call["result"] == "done"
    assert call["records"] == [fact]
    assert ["Insurer", "By January 15, 2027."] in call["transcript"]


def test_hand_off_ends_the_call():
    call = run(FakeClient(use("hand_off", missing=["expected_date"], tried="asked twice", next_action=NEXT)))
    assert call["result"] == "handoff"
    assert call["ending"]["missing"] == ["expected_date"]


def test_a_stuck_call_stops():
    call = run(FakeClient(*[say("When?") for _ in range(100)]))
    assert call["result"] == "ran_out_of_steps"


def test_check_blocks_a_made_up_fact_and_tells_the_agent():
    fake = {"field": "expected_date", "value": "2027-02-02", "quote": "By February 2, 2027."}
    steps = lambda: [use("record_fact", **fake), use("hand_off", missing=["expected_date"], tried="asked", next_action=NEXT)]

    client = FakeClient(*steps())
    assert run(client, use_check=True)["records"] == []
    assert "Blocked" in client.requests[-1]["input"][-2]["output"]

    assert run(FakeClient(*steps()), use_check=False)["records"] == [fake]


def test_early_finish_is_blocked_and_the_call_goes_on():
    fact = {"field": "expected_date", "value": "2027-01-15", "quote": "By January 15, 2027."}
    done = lambda: use("finish", next_action=NEXT)
    client = FakeClient(done(), say("When?"), use("record_fact", **fact), done())
    call = run(client)
    assert call["result"] == "done"
    assert call["records"] == [fact]
    assert any(who == "blocked" and "expected_date" in said for who, said in call["transcript"])


def test_without_the_check_an_early_finish_ends_the_call():
    call = run(FakeClient(use("finish", next_action=NEXT)), use_check=False)
    assert call["result"] == "done"
    assert call["records"] == []
