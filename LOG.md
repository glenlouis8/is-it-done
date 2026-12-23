# Project log

What we did, what broke, and what is still open. Newest at the bottom of each table.

**Who is who**
- **Insurer bot** (`bot.py`): pretends to be the insurance company. Answers questions from a script.
- **Caller** (`agent.py`): the AI that phones for the clinic. Asks, writes down facts, decides when it is done. This is the one we test.

**Goal date:** as soon as possible.

## Steps

| # | Date | Step | Status |
|---|---|---|---|
| 1 | Dec 21 | Project setup: uv, git, private GitHub repo | done, pushed |
| 2 | Dec 21 | Five made-up stories in `claims.yaml` | done |
| 3 | Dec 21 | Insurer bot in `bot.py` | done |
| 4 | Dec 21 | Switched from Gemini to OpenAI | done |
| 5 | Dec 22 | Caller in `agent.py`, and `run.py` to run all calls | done |
| 6 | Dec 22 | Read the AI calls together, check they feel real | done |
| 7 | Dec 22 | Done check in `check.py`: code that blocks a wrong "done" | done. Rule 1 (insurer must have said it) built. Rule 2 (value must match quote; dates in six styles) built and switched on. Rule 3 (no finish with facts missing) built. Rule 4 (insurer's dates disagree) built. Skipped with Glen: forced hand off after two tries, no saved call (128) ever got stuck |
| 8 | | 40 stories and a scorecard | **we are here**. 25 practice stories written: 5 kinds x 5 bot behaviors, 7 must end in handoff. Scorecard built in `score.py`. Practice runs with and without the check done. 15 locked stories written in `locked.yaml` after the agent was final, NOT run yet |
| 9 | Dec 23 | Ran the 15 locked stories, once: 3 times each, both models, check off and on, 180 calls, $2.52 (runs 2026-12-23_1558* and 1559*) | done, see problem 34. Agent, check and stories stay as they are |
| 10 | | Results page, README, video | not started |

## Problems

| # | Found | Problem | Status |
|---|---|---|---|
| 1 | Dec 21 | Bot answered "Thanks, goodbye" with "I can only answer questions about this claim" | fixed, has a test |
| 2 | Dec 22, by Glen | Bot misheard complaints. "You said two dates" was heard as `status`, not `deadline` | fixed in the prompt: right 5 of 5 times, was 2 of 5 |
| 3 | Dec 22 | Small-model caller sometimes asks a question and says "done" in the same moment, so it never hears the answer (3 of 15 calls). Could be the model, or how our code ends calls | open, check before trusting any score |
| 4 | Dec 22 | Small-model caller took the wrong deadline for Maya (denied, bot gives two dates) and said "done" (1 of 15 calls) | see problem 7, same trap |
| 5 | Dec 22 | Callers finish Ana's call (bill on hold) with next step "by unknown", though they have the date | fixed Dec 23: one line in Agent's instructions, for both versions. Before, 11 of 18 finished calls on hold said "unknown". After, 17 of 17 have the right date |
| 6 | Dec 22 | Bot answered every question in one breath, so Maya's two dates landed in the same reply | fixed: bot answers the first question and says "One question at a time, please." Has tests |
| 7 | Dec 22 | After fix 6, both models take Maya's wrong date, January 20, in every call (big 4 of 4, small 1 of 1). The story is unfair: the caller never hears the second date unless it asks about the deadline again, so it has no clue anything is wrong. The done check could not catch it either | fixed: caller now hears both dates in separate answers. Both models noticed and got February 19, 5 of 5 calls each |
| 8 | Dec 22 | Small-model caller made up a fact: saved "EFT 784193" as Sam's payment number (paid but missing, bot can't see the number) before the bot answered. It still handed off correctly at the end | fixed by rule 1. Replayed over saved calls: blocked 11 bad facts, this one included, and accepted the other 200 |
| 9 | Dec 22 | With fair stories and the new bot, even the small model mostly behaves, so the done check may have little to catch. Rerun all five stories several times on both models before building it | open, look at this first next time |
| 10 | Dec 22, by Glen | Rule 1 accepts a wrong value with a real quote ($500 with "We paid $920.00.") | fixed by rule 2, has tests. It has not fired in a real call yet: 0 blocks in 20 live calls and all saved ones |
| 11 | Dec 22, by Glen | Numbers said as words ("nine twenty") would be blocked even when right. Safe, costs one extra question. Our bot only uses digits | known limit, say so in README |
| 12 | Dec 22 | Small-model Agent said "done" on Omar's call (insurer wants doctor's notes) with fax number and call reference missing (1 of 15 calls) | fixed by rule 3. In 25 live calls it stopped early finishes in 2 (Omar, Sam); all 25 ended as expected |
| 13 | Dec 23 | Rule 4 knows only full dates, not other clashes (two amounts, two addresses). It checks that the insurer said the date again after both were heard, not that Agent asked about it. Any second date the insurer mentions counts as a clash unless the clinic already knew it | known limits, watch for them when writing the 40 stories |
| 14 | Dec 23 | Three new stories were unfair. Lily and Aisha (paid but missing) gave no full address, so both models handed off. Hannah (on hold, two dates never settled) let Agent finish before hearing the second date | fixed in the stories, not in Agent |
| 15 | Dec 23 | Small-model Agent saved "medical records" as Omar's document (insurer wants the doctor's notes) and said "done". All four rules pass it: real quote, nothing missing, but too vague to act on | open. The scorecard must compare facts with the truth, not only done or handoff |
| 16 | Dec 23 | Rule 4 false alarm: Rosa's story (on hold) mentions the date the claim arrived, so Agent had to confirm the real date once more | known, costs one question. See problem 13 |
| 17 | Dec 23 | Small-model Agent wrote "unknown" over a right fact on Fatima's call (denied, X-ray seen as a repeat), with the insurer's hello as the quote, then said "done". The quote is real and there is no number, so all four rules pass it | fixed: a value with no number must share a word with its quote (Glen spotted that blocking only the word "unknown" is weak). On saved calls it blocked 0 of 166 right word answers. In 30 live calls it stopped 6 bad notes |
| 18 | Dec 23 | Scorecard was too strict: wanted the word "patient", Agent wrote "Ana Reed" | fixed, has a test |
| 19 | Dec 23 | Scorecard does not grade the next action yet (who does what, by when), or repeat questions and turns, which the plan asks for | open |
| 20 | Dec 23 | Two runs that ended in the same second got the same file name, so one overwrote the other: 8 big-model calls lost from `runs/` | fixed: file names now include the split second |
| 21 | Dec 23 | Big-model Agent handed off Derek's call (on hold, half answers) though the bot could have answered. Missed at first because its run file was the one overwritten (problem 20) | instruction changed: stop only after two answers with nothing new. After that and the rewording below, 9 of 9 Derek calls went all the way (big 3, small 6), but it was rare before too (big model 1 of 4), so not proven. Also reworded Derek's reason, which sounded like a question to Agent |
| 22 | Dec 23 | Small-model Agent still gives up or forgets sometimes: Ana (on hold) no expected date, Hannah (on hold, two dates) never asked for the call reference | open, these are real Agent mistakes, the scorecard counts them |
| 23 | Dec 23 | First full comparison on the 25 practice stories, small model, 3 times each (runs 2026-12-23_1513*): check off 64 of 75 right with 8 false done, check on 71 of 75 right with 2 false done. Questions per call 5.8 and 5.9. Careful: Checker and stories were tuned on these same stories, and most of the false dones with the check off are problem 3 (asked a question and finished in the same moment) | first result, not final. The locked 15 decide |
| 24 | Dec 23 | Scorecard was too strict: right date with the visit date beside it was marked wrong | fixed, has a test |
| 25 | Dec 23 | Added to Agent's instructions, for both versions: never ask a question and end the call in the same turn. Small model still did it in 6 of 75 calls with the check off. Same 150 calls again (small model, runs after 15:22): check off 61 of 75 right with 12 false done, check on 69 of 75 right with 4 false done. Questions per call 5.8 and 5.8. The 4 left are vague answers the insurer really gave: Omar twice, Owen, Carl | this replaces the numbers in 23. Practice stories, not final |
| 26 | Dec 23 | Joel's call (insurer wants lab results), check off: Agent saved an invented document, deadline and fax number and said done. Good real example for the video | keep the run file |
| 27 | Dec 23 | Same 150 calls once more, nothing changed: check off 60 of 75 right with 10 false done, check on 70 of 75 with 3 false done. Added to round 25: check off 121 of 150 right with 22 false done, check on 139 of 150 right with 7 false done | practice result for the small model. Report both rounds together, never the nicer one |
| 28 | Dec 23 | Review before the locked stories. Checker accepts $200 when the insurer said $1,200.00, because the comma splits the number in two. It also blocks a right 1200 | fixed, has tests |
| 29 | Dec 23 | Review: Checker accepts "February 15, 2027" when the insurer said January 15, because it compares months only for dates written like 2027-01-15 | fixed, has tests |
| 30 | Dec 23 | Review: Agent is told to ask "one or two facts at a time", but the insurer answers only one | fixed: one fact at a time, for both versions |
| 31 | Dec 23 | Review, limits plain Python can't fix: "Do not send a corrected claim" would pass as "corrected claim". hand_off is never checked, so Agent can give up without asking for something (Hannah, on hold, two dates) | known limits, for README |
| 32 | Dec 23 | Same 150 calls after fixes 28 to 30 (small model, runs after 15:30): check off 69 of 75 right with 3 false done, check on 73 of 75 right with 1 false done. Questions per call 6.3 and 5.9. The clearer instruction helped both sides, most of all with the check off, so the gap is much smaller than in 27. Our confusing instruction had caused many of the earlier false dones | this replaces 27. Too few false dones to say much. Don't tune anything to widen the gap |
| 33 | Dec 23 | Agent and Checker called final with Glen, after the line about pending claims. Last check on practice stories (small model, 32 calls each way): check on 32 right, check off 28 right with 2 false done | don't change agent.py, check.py or score.py rules after the locked stories are run |
| 34 | Dec 23 | Locked result as first scored. Small model: check off 40 of 45 right, 4 false done; check on 43 of 45, 1 false done. Big model: check off 42 of 45, 3 false done; check on 44 of 45, 0 false done, 1 incomplete handoff | keep these numbers |
| 35 | Dec 23 | The big model's 3 false dones are the scorecard's fault. The answer was right in other words ("4 therapy units, exceeding the daily limit of 3", "after the filing deadline"). Corrected, big model: check off 45 of 45, check on 44 of 45. The small model's marks do not change | publish both, with the reason |
| 36 | Dec 23 | The big model's only miss with the check on was caused by the check. Kevin (denied, coverage ended): the insurer said "the visit date", Agent wrote 2026-10-07, which the clinic already knew, and rule 2 blocked it | don't fix after the exam. Say it openly in the README |
| 37 | Dec 23 | Wrote README.md from saved runs, and added `--small` to `run.py` so anyone can run the small model. First draft said the clearer instruction helped more than the check; the runs only support "about as much" | fixed before publishing |
| 38 | Dec 23 | Reworked README for a job application: main picture from a real exam call (Noah, paid but missing) where the check blocked five made-up quotes and all five facts ended right | done, numbers unchanged |

## Decisions to make

- Which model plays the caller: big (`gpt-6.2-sol`), small (`gpt-6-luna`), or both. Decide after Maya's story is fixed, since older counts came from the old bot.
