<div align="center">

# Is it really done?

**An AI agent asks an insurer's bot about a medical claim and says "done". This project checks whether that is true.**

I built this as a demo for the team at [SuperDial](https://www.superdial.com), after reading their [guide to claim status calls](https://www.superdial.com/blog/automate-claim-status-calls).

<img src="https://img.shields.io/badge/Python-3.12+-3776ab?logo=python&logoColor=white" alt="Python 3.12+"> <img src="https://img.shields.io/badge/tests-79_passing-2c6a4b" alt="79 tests passing"> <img src="https://img.shields.io/badge/data-all_made_up-555" alt="All data is made up">

[Results](#results) · [How it works](#how-it-works) · [What it does not prove](#what-this-does-not-prove) · [Run it](#run-it)

<img src="docs/images/hero.jpg" alt="Five answers the AI made up in one call, each blocked, next to what the insurer really said" width="860">

<sub>A real saved call: small model, check on, claim paid but the clinic can't find the money. <a href="runs/2026-12-23_155856_860669.json">Full call</a> (C-214).</sub>

<table>
<tr>
<td align="center" width="25%"><b>4 → 1</b><br><sub>false "done" in 45 calls, small model, check off → on</sub></td>
<td align="center" width="25%"><b>43 of 45</b><br><sub>calls right with the check, up from 40</sub></td>
<td align="center" width="25%"><b>$0.002</b><br><sub>per call, small model</sub></td>
<td align="center" width="25%"><b>15 locked claims</b><br><sub>written after the agent was final, run once</sub></td>
</tr>
</table>

</div>

---

## The problem

A wrong "done" is worse than no answer. The claim leaves the queue, someone posts a payment to the wrong place or misses a deadline, and nobody looks again until it is late.

SuperDial's guide describes calls that end with "still in process" and no reference number, so someone makes the same call again two weeks later. It says to count the claims that come back ready to work. That made me want to know: **can plain code tell whether a call is finished, instead of taking the AI's word for it?**

So I built the whole loop: an agent that asks, a fake insurer that dodges, a check that can refuse "done", and a scorecard that knows the truth. It is text only, and every patient, clinic and claim is made up. I made it on my own: SuperDial did not ask for it or review it, and I don't know how their system handles this today.

## Results

15 locked claims, each called 3 times, with the check off and on. 180 calls in total.

| | Check off | Check on |
|---|---|---|
| **Small model** (`gpt-6-luna`), right calls | 40 of 45 | **43 of 45** |
| Small model, false "done" | 4 | **1** |
| **Big model** (`gpt-6.2-sol`), right calls | **45 of 45** | 44 of 45 |
| Big model, false "done" | 0 | 0 |

- **The small model needed the check.** Without it, the same claim as in the picture ended as "done" with a made-up payment date and the wrong address ([full call](runs/2026-12-23_155858_903971.json)).
- **The big model did not.** It made no false "done" by itself, and the check caused its only miss.
- **What that suggests:** a small model with a check got close to a model that costs about 14 times more per call ($0.002 against $0.026). With 15 claims, that is a hint worth testing on real calls, not proof.

**The big model's numbers are corrected.** My scorecard first gave it 42 of 45 with the check off and 44 with it on. It had marked three right answers wrong because they used other words, such as "after the filing deadline" where my answer key wanted "filing limit". I found this by reading every call marked wrong, in all four groups. The correction makes my check look worse. `score.py` still prints the first scores.

A call is **right** when every fact matches the hidden truth, or when the insurer can't give a fact and the agent hands off to a person and says what is missing. A **false "done"** is when the agent says done with a fact wrong or missing.

## How it works

```mermaid
flowchart LR
    A["Agent<br/>(AI)"] -- "asks" --> I["Insurer<br/>(fake bot)"]
    I -- "answers" --> A
    A -- "save a fact, or done" --> C{"Check<br/>(plain Python)"}
    C -- "blocked, with the reason" --> A
    C -- "accepted" --> D["Done"]
    A -- "can't get the answer" --> H["Hand off<br/>to a person"]
```

The agent can save a fact, finish, or hand off to a person. To save a fact it must give the insurer's exact words. The check has four rules:

1. **The insurer really said it.** The quote must appear in the call.
2. **The value matches the quote.** Numbers and dates must be the same, and other answers must share a word with the quote.
3. **Nothing is missing.** No "done" until every required fact is saved.
4. **Dates don't clash.** If the insurer gave two dates, it must say one of them again before the agent can finish.

The check never sees the right answers. Only the scorecard does, after the call.

The insurer's facts come from a script. A small model only works out which question was asked, so the insurer can't make anything up.

## The stories

There are 40: 25 for practice and 15 locked. They cover five kinds of claim (not found, on hold, records needed, denied, paid but missing) and five kinds of insurer behavior (answers well, dodges, gives halves, contradicts itself, can't answer). In 12 of them the right ending is a handoff.

## What I learned

**A clear instruction helped about as much as the check.** I had told the agent to ask for "one or two facts at a time", but the insurer answers one question at a time. On the practice stories, with the check off, the small model made 22 false "done" in 150 calls. With the check on, it made 7 in 150. After I changed the instruction to "one fact at a time", it made 3 in 75 with no check at all.

**Telling a model a rule is not the same as enforcing it.** I told it never to ask a question and end the call in the same turn. With the check off, the small model still did it.

## What this does not prove

- **The sample is small.** 45 calls are 15 stories run 3 times, not 45 separate tests. 40 against 43 is a hint, not proof.
- **The test may be too friendly.** The stories and the check were written together, by the same side. Real insurers would be messier.
- **There is no voice.** Hold time, phone menus and misheard words are not tested.
- **The check can't judge meaning.** "Medical records" passes when the insurer said it, even if that is too vague to act on. "Do not send a corrected claim" could pass as "corrected claim".
- **It compares dates, not other facts.** If the insurer gives two amounts, the agent has to notice by itself.
- **It can block a right answer.** On Kevin's claim the insurer said "the visit date". The agent wrote the actual date, which the clinic already knew, and the check refused it. That was the big model's only miss. I left it in, because fixing it after the test would make the score meaningless.
- **Handoffs are not checked.** The agent can still give up too early.

## What I would do next with real calls

1. **Test on real transcripts first.** Count how often a call marked done needed a second call.
2. **Give the check what the clinic already knows,** such as the visit date. That would fix Kevin's claim.
3. **Compare amounts the way it compares dates,** so two different payments can't both slip by.
4. **Read numbers back on voice calls.** A misheard "fifteen" and "fifty" would pass a text check.

## Run it

You need [uv](https://docs.astral.sh/uv/) and an OpenAI key.

```bash
echo "OPENAI_API_KEY=your-key" > .env
uv run pytest                                           # tests, free, no key needed
uv run --env-file .env python bot.py C-102              # talk to the fake insurer yourself
uv run --env-file .env python run.py --small C-102      # one call with the small model
uv run --env-file .env python run.py --small --no-check # practice stories, check off
uv run python score.py runs/2026-12-23_155[89]*.json    # score the locked runs again
```

Leave out `--small` to use the big model. Add `--locked` to run the locked stories.

| File | What it is |
|---|---|
| `agent.py` | the AI agent and its instructions |
| `bot.py` | the fake insurer |
| `check.py` | the check, four rules |
| `score.py` | the scorecard |
| `claims.yaml`, `locked.yaml` | the stories, with the hidden truth |
| `run.py` | runs the calls and saves them |
| `runs/` | saved calls, including every one behind the table |
| `LOG.md` | every step and every problem I hit |

---

Built by **Glen Louis**, AI engineer in Buffalo, NY. [Portfolio](https://glen-louis.vercel.app) · [GitHub](https://github.com/glenlouis8)
