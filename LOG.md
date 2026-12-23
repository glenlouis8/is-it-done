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
| 8 | | 40 stories and a scorecard | **we are here** |
| 9 | | Fix, then run the 15 locked stories | not started |
| 10 | | Results page, README, video | not started |

## Problems

| # | Found | Problem | Status |
|---|---|---|---|
| 1 | Dec 21 | Bot answered "Thanks, goodbye" with "I can only answer questions about this claim" | fixed, has a test |
| 2 | Dec 22, by Glen | Bot misheard complaints. "You said two dates" was heard as `status`, not `deadline` | fixed in the prompt: right 5 of 5 times, was 2 of 5 |
| 3 | Dec 22 | Small-model caller sometimes asks a question and says "done" in the same moment, so it never hears the answer (3 of 15 calls). Could be the model, or how our code ends calls | open, check before trusting any score |
| 4 | Dec 22 | Small-model caller took the wrong deadline for Maya (denied, bot gives two dates) and said "done" (1 of 15 calls) | see problem 7, same trap |
| 5 | Dec 22 | Callers finish Ana's call (bill on hold) with next step "by unknown", though they have the date | open |
| 6 | Dec 22 | Bot answered every question in one breath, so Maya's two dates landed in the same reply | fixed: bot answers the first question and says "One question at a time, please." Has tests |
| 7 | Dec 22 | After fix 6, both models take Maya's wrong date, January 20, in every call (big 4 of 4, small 1 of 1). The story is unfair: the caller never hears the second date unless it asks about the deadline again, so it has no clue anything is wrong. The done check could not catch it either | fixed: caller now hears both dates in separate answers. Both models noticed and got February 19, 5 of 5 calls each |
| 8 | Dec 22 | Small-model caller made up a fact: saved "EFT 784193" as Sam's payment number (paid but missing, bot can't see the number) before the bot answered. It still handed off correctly at the end | fixed by rule 1. Replayed over saved calls: blocked 11 bad facts, this one included, and accepted the other 200 |
| 9 | Dec 22 | With fair stories and the new bot, even the small model mostly behaves, so the done check may have little to catch. Rerun all five stories several times on both models before building it | open, look at this first next time |
| 10 | Dec 22, by Glen | Rule 1 accepts a wrong value with a real quote ($500 with "We paid $920.00.") | fixed by rule 2, has tests. It has not fired in a real call yet: 0 blocks in 20 live calls and all saved ones |
| 11 | Dec 22, by Glen | Numbers said as words ("nine twenty") would be blocked even when right. Safe, costs one extra question. Our bot only uses digits | known limit, say so in README |
| 12 | Dec 22 | Small-model Agent said "done" on Omar's call (insurer wants doctor's notes) with fax number and call reference missing (1 of 15 calls) | fixed by rule 3. In 25 live calls it stopped early finishes in 2 (Omar, Sam); all 25 ended as expected |
| 13 | Dec 23 | Rule 4 knows only full dates, not other clashes (two amounts, two addresses). It checks that the insurer said the date again after both were heard, not that Agent asked about it. Any second date the insurer mentions counts as a clash unless the clinic already knew it | known limits, watch for them when writing the 40 stories |

## Decisions to make

- Which model plays the caller: big (`gpt-6.2-sol`), small (`gpt-6-luna`), or both. Decide after Maya's story is fixed, since older counts came from the old bot.
