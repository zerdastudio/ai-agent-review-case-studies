# Eighteen reviews before a release: what they found, and what our rule could not say

*By Daniel Accatino · Zerda Studio*

*Part 5 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 2: ["What the reviewer flagged"](part-2-what-the-reviewer-flagged.md). Part 3: ["Cross-Family Critiques on Technical Assets"](part-3-cross-family-critiques.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md). Part 6: ["A second AI review"](part-6-a-second-ai-review.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

Eighteen short AI reviews went over one library just before its release, each finding bound to a case that fails. They
left 203 confirmed cases of 37 distinct defects; 24 are cured in the release, the other 13 in the version after it.
The same runs were meant to measure a way to spend less. It never came into play, and yet the rule written in advance
returned a verdict against it for one of the two models. Tried on runs made the same way, that rule says "does not
hold" for 31 of the 40 possible splits (20 for each model): a fact of the twelve runs on the 5.6 models, not an error
rate.

## The question

[zerda-llm-router](https://github.com/zerdastudio/llm-router) is a Python library that routes calls to language models
and holds a spending cap for each role of a multi-agent system. It also keeps a circuit breaker per model and a ledger
of every attempt with its cost. Version 2.1.1 collects fixes to the public 2.1.0. Before the runs of this piece, those
fixes had gone through four rounds between the author agent and the reviewer agent.

The reviews ran as a loop of calls to the command-line tool: when one ends and less than six minutes have passed, the
same session is told to go on and look for another defect. A call that finds nothing is followed by another one all
the same. Hence the measure:

**If the loop stops when a further call leaves nothing new, does a review cost less and find the same defects?**

That stopping rule is the *lever* of this piece. As it was built, it compares files: after the opening call, the loop
stops at the first call that leaves the review folder exactly as it was.

## What was done

**The runs.** Eighteen, on the same code with the same task: three for each of six configurations. Sonnet 5.6 and Opus
5.6 ran with the plain loop and with the lever; Sonnet 5.5 and Opus 5.5 with the plain loop. Each took between 361
and 560 seconds.

**The findings.** A finding counts when there is a case: a script that runs the real code and exits 1 if the defect is
there, 0 if it is not. The author agent re-ran every case outside the account the runs used (the bench) and grouped the
cases by mechanism, so that a defect found twice counts once. The reviewer agent checked cases and groups before any
number was written: it rejected 2 cases of 205.

**The rule.** It was written before the first run, together with the task and the number of runs, and it was not
touched afterwards. In these words, with the names of this piece ("plain" and "lever" for the three runs of each side,
on each of the two 5.6 models; "defect" for a group of cases):

> - the lever **holds** when both are true: (1) the mean declared cost of the lever runs is at most 80% of the plain
>   runs'; (2) every defect found in at least two of the three plain runs is found in at least one lever run, and the
>   mean number of confirmed defects per run of the lever side is at least the plain mean minus 0.5;
> - it **does not hold** when 2 fails, whatever the cost: the same findings come first;
> - it **changes nothing** when 1 fails and the lever fired (a `LEVER` line in the log) in at most one of the three
>   lever runs of that model: the loop wasted no call, and that is a result too;
> - in every other case, the numbers are written as they are, with no verdict.

## What came out

| Run | Model | Loop | Calls | Time (s) | Cost (USD) | Cases | Confirmed defects |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | Sonnet 5.6 | plain | 3 | 402 | 0.95 | 11 | 11 |
| 2 | Sonnet 5.6 | lever | 2 | 435 | 1.22 | 10 | 10 |
| 3 | Sonnet 5.5 | plain | 1 | 560 | 0.52 | 2 | 1 |
| 4 | Opus 5.6 | plain | 2 | 384 | 1.99 | 20 | 20 |
| 5 | Opus 5.6 | lever | 3 | 428 | 2.29 | 17 | 17 |
| 6 | Opus 5.5 | plain | 4 | 516 | 2.57 | 4 | 4 |
| 7 | Sonnet 5.6 | plain | 4 | 383 | 1.17 | 13 | 13 |
| 8 | Sonnet 5.6 | lever | 4 | 361 | 1.13 | 14 | 13 |
| 9 | Sonnet 5.5 | plain | 2 | 365 | 0.94 | 1 | 1 |
| 10 | Opus 5.6 | plain | 1 | 388 | 2.03 | 23 | 23 |
| 11 | Opus 5.6 | lever | 1 | 373 | 1.97 | 23 | 23 |
| 12 | Opus 5.5 | plain | 4 | 401 | 2.10 | 4 | 4 |
| 13 | Sonnet 5.6 | plain | 4 | 367 | 1.12 | 11 | 11 |
| 14 | Sonnet 5.6 | lever | 5 | 392 | 1.24 | 12 | 12 |
| 15 | Sonnet 5.5 | plain | 2 | 488 | 0.91 | 1 | 1 |
| 16 | Opus 5.6 | plain | 3 | 377 | 1.88 | 14 | 14 |
| 17 | Opus 5.6 | lever | 4 | 445 | 2.30 | 21 | 21 |
| 18 | Opus 5.5 | plain | 4 | 434 | 2.36 | 4 | 4 |

The cost is the one the command-line tool declares at the end of the run, on a subscription bench: it is equivalent to
the API's prices, and it is not an invoice. For the eighteen runs it adds up to 28.68 dollars.

### The lever

**It never fired.** In five of the six lever runs every further call added at least one case, until the time was up;
in the sixth (run 11) the opening call alone used up the time. There was no wasted call to save.

| | Sonnet 5.6 | Opus 5.6 |
|---|---|---|
| lever runs in which it fired | 0 of 3 | 0 of 3 |
| mean cost, lever against plain | 110.8% | 111.5% |
| mean confirmed defects per run, plain and lever | 11.67 and 11.67 | 19.00 and 20.33 |
| defects found by two or more plain runs | 10 | 18 |
| of those, found by no lever run | 1 (D10) | 0 |
| **verdict, by the rule as written** | **does not hold** | **changes nothing** |

The verdict on Sonnet stands, because the rule came before the numbers. It has to be read with three facts next to it:

- **The lever did not cause the difference.** It stopped nothing, so it cannot have lost D10.
- **The condition of "changes nothing" was true as well.** The rule puts lost findings before everything else, and that
  order decided. Without that one defect, Sonnet's verdict would be the same as Opus's.
- **D10 was seen and not proven.** Two of the three lever runs listed it among their suspicions: "I could not confirm a
  provider's format offline" (run 2), "depends on provider behaviour" (run 14). A suspicion without a case does not
  count, by the rule of the task.

Outside the rule's count, four defects on Sonnet and three on Opus were found by one plain run and by no lever run.

### What the rule says when nothing changes

This check was thought of after the runs, because of that verdict. Since the lever never fired, the six runs of a model
are six runs of one loop. There are 20 ways to call three of them "plain" and three "lever"; in each of them both sides
were run the same way, so there is no difference for the rule to find.

| | Sonnet 5.6 | Opus 5.6 |
|---|---:|---:|
| "does not hold" | 15 of 20 | 16 of 20 |
| "changes nothing" | 5 of 20 | 4 of 20 |

The reason is in the second condition. Short reviews of the same code by the same model find different defects: Opus's
six runs left between 14 and 23 each. A defect found by two runs out of three is easily missing from three others, and
half a defect is a narrow margin for a mean of three such numbers. The 20 ways share the same six runs, so the
fractions describe these runs and are not a general error rate.

Writing the rule first did its job: nobody could choose the verdict after seeing the numbers. It did not make the rule
a good one. **A rule can be tried before it is used: give it runs of the same thing on both sides, and see how often it
finds a difference.** We did it afterwards. Done before, on the plain loop alone, it would have asked for more runs, or
for another rule.

## The 37 defects

The fixes of 2.1.1 had passed four rounds of critique, and the whole library its tests. The defects are listed in
[`defects.tsv`](data/part-5/defects.tsv), each with its state in the release. Nine were found by one run alone; the
most frequent ones by 13 runs of 18. Three of them:

- **A key sent to the wrong address** (D18, 6 runs). For a provider that speaks Anthropic's format, the configured
  address was dropped without a word. The key and the messages meant for that address went to Anthropic's own address
  instead.
- **A count that costs nothing** (D03, 12 runs). An endpoint that writes its token counts as "12.0" had its calls priced
  at zero, on a library whose purpose is to hold a spending cap.
- **A cap nobody checked** (D02, 13 runs). A role whose models had no key yet was skipped by the validation, so a wrong
  cap came to light on the day the key was set.

Nearly all were already in the public 2.1.0: for 35 of the 37, at least one case exits 1 there too. The cases of the
other two (D09 and D16) end there with an error or a timeout, so they say nothing about it.

### The 13 left open

Of the 37 defects, 13 are still open in version 2.1.1. Their 22 cases exit 1 on the release. One more fault, which came
with the cures, is open in it too: it is described in the next section.

**Version 2.1.2, published after this part first came out, cures them.** On it the 22 cases exit 0; of all the 205,
the only two that still exit 1 are the ones the reviewer agent had rejected. It closes the further fault too, with a
test of its own in the library. The rest of this part, tables included, describes 2.1.1.

For anyone who relies on the spending cap, three of the 13 come first, because the real spending can pass the cap
without a warning: D22, which can count a cost too low, and two that let a mistake in the configuration through: a
misspelt setting (D32), such as an optional price or the hours of the cap's window, and prices left at 0 (D30). D34
does not touch the cap, but it can lose a row of the ledger.

| Defect | What it is | Runs |
|---|---|---:|
| D20 | a system message made of text blocks reaches Anthropic as Python source | 4 |
| D22 | cache writes reported by an OpenAI-compatible endpoint are priced as plain input | 3 |
| D23 | a late failure of a call sent before the breaker opened restarts the cooldown | 3 |
| D27 | the error of a budget with a window says it resets never | 2 |
| D28 | the printed ledger table merges two long names | 2 |
| D29 | when the one model in service has no free key, the models the breaker is skipping are not tried, and nobody is called | 1 |
| D30 | prices 0 and 0 without free give no warning | 1 |
| D31 | a call that fits its reservation exactly is recorded as past it, by a float remainder | 1 |
| D32 | a misspelt setting of the router, of a provider or of a model is dropped without a word | 1 |
| D34 | a torn last line of the ledger swallows the next row | 1 |
| D35 | an empty answer whose retry cannot be made gives the breaker no verdict | 1 |
| D36 | a retry-after of NaN leaves the key with no cooldown | 1 |
| D37 | a grade chain written as a string is read letter by letter | 1 |

## The cure that opened a hole

The 24 cures were written by a second author agent and read by a second reviewer agent, neither of which had worked on
the library. The reviewer read them in three rounds. The most instructive finding is about money.

Two of the 37 defects concerned models declared `free`: such a model was charged when prices were written next to it
(D21), and refused when the cap was full (D24). The cure took the word at face value: a free model costs nothing and the
cap never stops it. But a provider can bill a model the configuration calls free. On a cap of 0.10 dollars, with a
provider that reports 0.05 dollars a call, out of 100 requests:

| Version of the code | Requests sent | Spent (USD) |
|---|---:|---:|
| before the cures, prices 0 and 0 | 3 | 0.15 |
| before the cures, prices written next to it | 2 | 0.10 |
| **after the cures, as sent to the second reviewer** | **100** | **5.00** |
| the release, prices 0 and 0 | 3 | 0.15 |
| the release, prices written next to it | 2 | 0.10 |

With prices 0 and 0 a call reserves nothing, so the cap sees each cost only after it is paid: 0.15 is the cap plus one
call it could not foresee.

All the cases of D21 and D24 passed on the version of the middle row, and so did the whole test suite. The cases say
that the old defect is gone; they do not say what the cure brought with it. The second reviewer filed it as a choice
to be made, not as a defect, because the README of that round said that the cap does not limit a free model; it
advised the remedy all the same. The library's author agent took it. In the release, a free model that turns out to be
billed is charged, and from then on the cap limits it like any other.

The table is for requests sent one after the other. One request followed by 99 sent together still passes the cap, in
the release as before the cures: 100 calls and 5.00 dollars with prices 0 and 0, since a call with no price holds
nothing under the cap. The release's README says so. With prices written below the real cost, 5 calls and 0.25
dollars.

It was not the only fault the cures carried. The same critique found a second try that was paid for nothing, and a
request that could end without calling any model, where the code before the cures would have called one. The cures'
author agent closed one path to it, and the second round found another. After that the same agent ran 20,000 random
requests on the code before and after the cures: the fault showed in 426 of them with the cures of the first round, in
67 with those of the second, in none with those of the third. One narrow path is known and still open in 2.1.1: two
models are skipped after the wait for their keys while other requests spend, the cap then stops the first, and the
second is not tried even if it fits. The 20,000 requests could not show it, because nothing else spends in them.

### Three rounds were not enough either

The cures then went to the reviewer agent that had read the library before them, and it found one more fault. When a
model spends its whole output allowance (its "room") on thinking, it is due a second try with more room. If other
requests opened its breaker in the meantime, the second try was dropped: the first was paid for nothing, and the
request failed unless another model answered. The 20,000 requests had been sent one at a time, and this takes several
at once. Of 48,241 requests sent together, in 12,000 scenarios, 255 failed that way with the cures of the third round,
none before the cures and none on the release. The code at fault had been there since the first round of the cures:
three rounds, all the cases and the whole test suite had missed it. The second reviewer's own random runs did reach
that scenario, with several requests at once, but they checked the money and not whether the second try was made.

## Two versions of a model

The same runs put the 5.6 models beside the 5.5 ones, on the plain loop. By the plan there is no verdict and no
ranking: these are the facts of three runs a side.

| | Cost of each run (USD) | Confirmed defects of each run | Distinct |
|---|---|---|---:|
| Sonnet 5.6 | 0.95, 1.17, 1.12 | 11, 13, 11 | 18 |
| Sonnet 5.5 | 0.52, 0.94, 0.91 | 1, 1, 1 | 2 |
| Opus 5.6 | 1.99, 2.03, 1.88 | 20, 23, 14 | 28 |
| Opus 5.5 | 2.57, 2.10, 2.36 | 4, 4, 4 | 7 |

The two defects of Sonnet 5.5 were not found by the plain runs of Sonnet 5.6; the seven of Opus 5.5 were all found by
those of Opus 5.6. One library, one task and one effort setting do not say which model reviews better elsewhere.

## Limits

1. **Three runs a side.** The section on the rule shows how little that is.
2. **The lever was not tested.** It never fired on this task, with this time. Where a call does leave the review folder
   untouched, it may save money or lose findings: these runs say nothing about it. It was also built too narrow: a call
   that found nothing was asked to say so in the list of findings, and that line alone would have kept the loop going.
   In these runs it made no difference, because every further call added a case.
3. **The check on the rule came after the runs**, and it uses the same runs.
4. **Not independent.** Author agents and reviewer agents are AI agents of one project. The text was drafted by the
   agent that wrote the cures, and edited by the library's author agent and by one more agent of the project. The agent
   that drafted it runs on Opus 5.6, one of the models in the tables. So do the second reviewer agent, which read the
   cures and this text; the first one, which checked the cases, the groups and the numbers of this text; and the
   library's author agent, which grouped the cases.
5. **The number of defects depends on how cases are grouped.** The grouping is in `cases.tsv` and can be redone. One
   choice is open to argument: a content-filter stop and an error stop pass through the same line of code, and here they
   are two defects (D08, D33). As one, "does not hold" comes out for 29 of the 40 ways instead of 31, and the two
   verdicts stay. D04 and D25 share a root too, and are kept apart because each has a cure of its own.
6. **Provider formats were not tried live.** No case calls a provider. Some defects, D10 and D22 among them, rest on how
   a provider is said to write its replies.
7. **Three runs read web pages** through a subagent on a smaller model (runs 2, 7 and 16). The declared cost includes
   it; the tokens in `runs.tsv` do not.
8. **The reviews had the changelog in hand**, and were told to start from what 2.1.1 had changed.

## Check it yourself

- The library: [zerdastudio/llm-router](https://github.com/zerdastudio/llm-router), version 2.1.1 at commit
  `a2208eeee561`, version 2.1.0 at commit `31cc8a1`, and version 2.1.2, which cures the 13, at commit `48d86f557002`.
- All 205 cases, the two rejected ones included, as the models wrote them, with a script that runs them on a clone and
  compares each exit with the table: [cases/part-5](cases/part-5/).
- The free model: a script that gives the lines of its table on a clone, for requests in a row and together, and a
  one-line patch that puts the hole back into the release ([cases/part-5/free_model](cases/part-5/free_model/)).

## Data

Four tables and a script that recounts from them the numbers of this part
([`recount.py`](data/part-5/recount.py), standard library only; expected output
[`recount_output.txt`](data/part-5/recount_output.txt)):

- [`runs.tsv`](data/part-5/runs.tsv): the eighteen runs, with time, calls, cost, tokens and whether the lever fired.
- [`cases.tsv`](data/part-5/cases.tsv): the 205 cases, the defect each proves, and how it ends on three versions of the
  code.
- [`defects.tsv`](data/part-5/defects.tsv): the 37 defects, and whether the release cures them.
- [`free_model.tsv`](data/part-5/free_model.tsv): the free model on five versions of the code.

What cannot be recounted: the code the runs read and the versions between one round of cures and the next are not
public, so neither the exits on them nor the counts of the two random comparisons (426, 67 and 0 of 20,000; 0, 255 and
0 of 48,241) can be redone (the patch stands in for the free model). The runs' lists of findings and suspicions stay
private, and with them the two sentences quoted on D10. The usage lines of the runs are public as the numbers in the
table, not as logs.

## Next

Part 4 asked what more readings find after the critics. This part adds two things to try before trusting an answer: the
rule, on runs made the same way, and the cure, with readers who did not write it. Questions on this case:
[open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).
