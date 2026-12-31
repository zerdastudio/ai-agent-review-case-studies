# After the fixes: what changed, and what a new review still finds

*By Daniel Accatino · Zerda Studio*

*Part 7 of 7, the last, in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent
changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 2: ["What the reviewer
flagged"](part-2-what-the-reviewer-flagged.md). Part 3: ["Cross-Family Critiques on Technical
Assets"](part-3-cross-family-critiques.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md).
Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 6: ["A second AI
review"](part-6-a-second-ai-review.md).*

The earlier studies followed AI reviews from delivery records to failing cases. This final study runs the published
cases of parts 5 and 6 again on later releases, and reviews one of the two libraries again.

## In short

- **Of the 42 defects that part 6 accepted, 28 no longer show in any of its published cases.** One is gone in part,
  eight are still there and are now written in the documents, and five are as they were. The count is on version 2.0.6,
  two releases after the review.
- **Every fix that was declared held in the published cases.** Version 2.0.5 was said to cure 22 of them in the code:
  all 22 are gone in the published cases, and still gone one release later. On the library of part 5, the 37 defects are
  gone since 2.1.2 and none came back in the three releases after it.
- **"Dealt with" is not "fixed".** Seven more were answered in 2.0.5 with words or a warning. In six of them the code
  does what it did before.
- **A new review finds fewer defects, and still finds some.** Thirty new reviews, half on each version, were judged by
  two AI models. By one judge a review of 2.0.4 has 8.27 accepted defects on average and one of 2.0.6 has 3.33; by the
  other, 9.40 and 3.40.
- **On 2.0.6 at least one judge accepts 11 of the 15 candidates.** Four are other forms of defects that we had called
  corrected, and one of those was found by all fifteen reviews. Five are outside the list of part 6, and were new to us.

## The question

A review ends with a list, and the author answers it: cured, documented, left. Part 2 counted 738 defects as fixed, and
had to say that "fixed" is what the letters say. Here the code can answer. **After the review and the fixes, what really
changed, and what does a new review still find?**

The material is public. Part 6 left 398 cases, scripts that run the real library and exit 1 if what they show is there,
for 50 candidate defects of [zerda-vector-memory](https://github.com/zerdastudio/vector-memory) 2.0.4. Two judges
accepted 42 of them, one or both. Two releases came after: 2.0.5 and 2.0.6.

## First half: the old cases on the new code

**A check before anything else.** The cases had to give the published result again on 2.0.4, or there was nothing to
compare. All 398 exit 1, as published, and on 2.0.5 every exit is the published one. The packages were taken from PyPI.
Two agents ran them separately, each with its own program, and got the same exits on the three versions.

| Version | exit 0: not there | exit 1: still there | the case itself breaks |
|---|---:|---:|---:|
| 2.0.4, the code reviewed | 0 | 398 | 0 |
| 2.0.5 | 249 | 147 | 2 |
| 2.0.6 | 285 | 111 | 2 |

Cases are not defects: one defect has from 1 to 30 of them. So each defect got one outcome, by a rule written before the
count. **Corrected** means that the behaviour does not come back in any case that showed it on 2.0.4; **in part**, in
some and not in others; **documented**, that the code does the same and a sentence, a message or a warning now says it;
**left**, that nothing changed. A case that breaks by itself is not a fix.

| Outcome on 2.0.6 | Defects, of 42 | Accepted by both judges | By one |
|---|---:|---:|---:|
| **corrected** (22 since 2.0.5, 6 since 2.0.6) | **28** | 21 | 7 |
| corrected in part | 1 | 1 | 0 |
| documented only | 8 | 4 | 4 |
| left | 5 | 1 | 4 |

The eight candidates that both judges had refused are kept apart. All eight are still there: nobody had promised to
change them.

### What was said, and what the code does

Part 6 told what 2.0.5 did about each defect, in the words of the agent that wrote the fixes. The cases can check them:

| Said of 2.0.5 | Defects | On 2.0.6, by the cases |
|---|---:|---|
| cured in the code | 22 | 22 corrected |
| a warning in the log | 2 | 2 still behave as before |
| cured with words only | 5 | 4 still behave as before, 1 corrected in part |
| left as they were | 13 | 6 corrected by 2.0.6, 2 documented by it, 5 left |

- **In the published cases the word "cured" held, 22 times of 22,** when it meant the code. The second half looks beyond
  those cases.
- **Words and warnings are an answer, not a fix.** A README that states a limit is better than one that hides it, and a
  judge who reads the new README may well stop calling it a defect. The program still does the same thing. Whoever
  counts closed items as fixed counts these too.
- **A "no" was changed by reading again.** Thirteen defects had been left because the maintainer's first reading said
  they were none. Later readings said yes to seven of them and part 6 named the seven: 2.0.6 corrected five and
  documented two. It also corrected one that every later reading had refused. The five left had a no in all three.

**Some outcomes need more than the exits,** and are told one by one in the [table](data/part-7/outcomes.tsv). The two
broken cases of `broken_pipe` read a line that the fixed command no longer prints: with that one read made safe they
exit 1 on 2.0.4 and 0 after. One case of `old_hit` shows two defects at once, and fails for the other one.
`moved_same_text` was cured "with words", yet 4 of its 21 cases pass: they looked for a wrong label that is now right,
while the memory still comes back. And two defects that part 6 calls "left" are documented since 2.0.6.

### The library of part 5

The 205 cases of part 5, on five releases of [zerda-llm-router](https://github.com/zerdastudio/llm-router):

| Version | exit 0 | exit 1 | Defects still shown, of 37 |
|---|---:|---:|---:|
| 2.1.1, the release of part 5 | 181 | 24 | 13 |
| 2.1.2 | 203 | 2 | 0 |
| 2.1.3, 2.1.4, 2.1.5 | 203 | 2 | 0 |

The two that still exit 1 are the two that part 5 had not confirmed as defects. In the old cases, no fix was undone by
the changes that followed.

### What the old cases cannot see

They only look where a review has already looked. The same two libraries show it: version 2.1.5 of the router exists to
repair what 2.1.4 had changed in cancellations, and [its
changelog](https://github.com/zerdastudio/llm-router/blob/main/CHANGELOG.md) says so. On 2.1.4 the 205 old cases had
seen nothing wrong. **A list of closed defects says that the list is closed.**

## Second half: the same review, done again now

The same kind of review was done again, on the old code and on the cured code, by readers who did not know which one
they had. The design was fixed before the first run.

**The reviews.** Thirty, all by Claude (`claude-opus-5-6` in Claude Code 2.1.357) with the task and the time of part 6:
fifteen on 2.0.4 and fifteen on 2.0.6, in pairs, the first of each pair drawn by lot. All thirty count; one had its
second session cut by the time. The changelog, the history and the version number were taken away, and the network
opened only to the provider: today the changelog online names many of these defects. One thing still told the versions
apart: 2.0.6 has a longer README and more tests.

**From cases to defects.** The reviews left 218 cases, and each exits 1 on the code it was written for, twice out of
two. One of them depends on timing: run forty times on 2.0.6, it exits 1 thirty times. Another was taken out before the
votes, because we had made it ourselves: it accused the library of a wrong version number, and the number was the one we
had put there to hide the real one. The other 217 are public. Two agents grouped them apart, one of them without knowing
which review had written what, against the list of the 50 of part 6 and beside it: 215 cases of 218 fell in the same
groups. The other three were settled by trying one change in the code.

| | On 2.0.4 | On 2.0.6 |
|---|---:|---:|
| Reviews | 15 | 15 |
| Cases | 152 | 65 |
| Candidate defects | 23 | 15 |
| of these, in the list of part 6 | 23 | 8 |
| outside the list | 0 | 7 |
| Candidates for each review, on average | 10.07 | 4.27 |

**A reader of today finds on 2.0.4 what part 6 found.** Its fifteen first reviews had 9.80 candidates each and 23 in
all; these have 10.07 and 23, eighteen of them the same. And not one is outside the list. Before any vote this says one
thing: on the old code, this kind of reader comes back with the same list.

### How many are defects, by two judges

The judges and the rule are those of part 6: `k3.1-pro` (Kimi) and `gemini-helium-high` (Gemini), three sessions each,
and a candidate is accepted with at least two yes. The text they were given is the same too, with one question more and
without the changelog. Each was judged with the code and the README of the version it was found on. All the votes came
in. Two calls were made once more: one had been stopped by the end of the quota, and one had written its answer in the
wrong folder. Asked again, the second gave the same answer. Four false claims for each version, behaviours that the
README states or a test wants, were mixed in: neither judge accepted one. The network was open to the judges, and the
logs of their 56 calls show no use of the web.

One question was new. For each defect the judge said what the caller meets, and here **serious** means that at least two
sessions said a wrong result with no sign of it, or a text or a store lost. Nearly all the others are loud: an error, or
a refused call.

| | k3.1-pro, 2.0.4 | k3.1-pro, 2.0.6 | gemini-helium-high, 2.0.4 | gemini-helium-high, 2.0.6 |
|---|---:|---:|---:|---:|
| Candidates accepted | 19 of 23 | 10 of 15 | 22 of 23 | 10 of 15 |
| of these, serious | 13 | 4 | 18 | 5 |
| **Accepted for each review, on average** | **8.27** | **3.33** | **9.40** | **3.40** |
| serious for each review | 5.80 | 1.00 | 7.67 | 1.13 |
| without the eight documented only | 7.13 | 3.33 | 8.20 | 3.40 |

**By the rule, a review of 2.0.6 finds fewer defects:** 4.93 fewer for one judge (95% interval, from 3.90 to 6.00) and
6.00 fewer for the other (from 4.90 to 7.10). The two groups do not even touch: for both judges the poorest review of
2.0.4 has 7 accepted defects, and the richest of 2.0.6 has 6.

**This was almost decided before the runs, and the design says so.** The first half had already shown that most of the
known defects were gone, and a simulation gave "fewer" in at least 90 draws of 100 as long as a review of 2.0.6 found no
more than four new defects. So the word says that most of the fixes hold when somebody looks again. It does not say how
many defects are left. The number to keep is the other one: **after two releases of fixes, a review still finds more
than three defects on average.**

### What a review of 2.0.6 still finds

**Four defects that the first half calls corrected came back in another form.** Their published cases no longer show
them, and new ones show the same mechanism from another side. Both judges accept all four; `broken_pipe` and `distance`
are serious for both.

| Defect | Reviews of 2.0.6 that found it, of 15 | What is left |
|---|---:|---|
| `reembed_stops` | 15 | the move to a new model now goes past a text that the provider refuses, but if many are refused it can take the provider for broken and give up, although it works |
| `broken_pipe` | 6 | the exit code is right when the reader of the output closes first; when the report cannot be written, as on a full disk, a good model still ends with an error, exit 1 or 120 |
| `late_error` | 3 | if the reranker's own request is cancelled while the store closes, the call ends as cancelled, and not with the error promised |
| `distance` | 2 | `calibrate` can call two pairs separated when they are at the same distance, for a difference in the last digit; on 2.0.4 these two cases pass |

The first is the plainest result of this part. **It was declared cured, its published cases say cured, and all fifteen
new reviews found it again.** The fix had answered the published cases, and the defect was wider than they were. We knew
of this form before the reviews, and had not published it.

**Four more were never cured.** `underflow_policy` (9 reviews) and `skipped_write` (3) had been left as they were: both
judges accept them, and the second is serious for both. `forget_twice` (7) and `cohere_reply` (1) had been refused by
both judges in part 6, and both refuse them again. **None of the eight documented only was reported on 2.0.6.**

**Seven are outside the list, and new to us too.** Each judge accepts four, three of them the same; two are accepted by
neither. Five of the seven were already in 2.0.4: their cases exit 1 there as well, and no review of 2.0.4 had reported
them, in part 6 or now. With the known defects out of the way, a reader may have time to look elsewhere.

| New candidate | Reviews | Seen in 2.0.4 | Accepted by | Serious for |
|---|---:|---|---|---|
| a call made while `close` still waits for a write is refused, instead of opening the store again | 5 | yes | both | neither |
| during a move to another vector size, a query looks first among the old ones | 4 | yes | both | both |
| if another store forgets a memory while the merger works, the merged text goes into the forgotten memory, and no search finds it | 3 | yes | neither | |
| `calibrate` refuses a threshold and prints, rounded, an interval that contains it | 2 | yes | gemini-helium-high | gemini-helium-high |
| a request cancelled inside the merger comes out as a cancellation of the whole call | 1 | yes | k3.1-pro | neither |
| with numpy set to raise on underflow, `calibrate` fails on two very close texts | 2 | **no** | both | neither |
| the test embedder leaves out common words, "not" among them: a sentence and its negation can be at distance 0 | 1 | **no** | neither | |

**Of the two not seen in 2.0.4, one was brought by a fix.** 2.0.5 rewrote the distance to cure `distance`, and the new
formula can go below the smallest number where the old one did not. The other form of `distance`, in the table above,
came with the same change. The second was there before, hidden: the words left out are the same in 2.0.4, where a
rounding kept the distance just above zero. The exact distance made it visible, and a new sentence of the documentation
promises more. With the old distance put back in 2.0.6, the cases of all three pass again.

**This does not say that 2.0.6 has more hidden defects than 2.0.4.** We wrote before the runs that new defects would
appear on 2.0.6 even if the fixes had brought none, and that no winner would be named on this count.

### When only the words change

Six defects of part 6 do on 2.0.6 what they did on 2.0.4, and only the words changed: the README, a docstring, or a
message of `calibrate`. The same scripts of part 6 were shown again to both judges, once with each version:

| Defect | k3.1-pro, yes with 2.0.4 | with 2.0.6 | gemini-helium-high, yes with 2.0.4 | with 2.0.6 |
|---|---:|---:|---:|---:|
| `readme_signature` | 3 of 3 | 0 of 3 | 3 of 3 | 0 of 3 |
| `open_waiter` | 3 of 3 | 1 of 3 | 3 of 3 | 0 of 3 |
| `update_interval` | 2 of 3 | 0 of 3 | 3 of 3 | 0 of 3 |
| `hash_bucket` | 3 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| `calibrate_together` | 2 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| `calibrate_merge_alone` | 2 of 3 | 1 of 3 | 0 of 3 | 0 of 3 |

On 2.0.4 the judges accept nine times of twelve, on 2.0.6 never. **For these judges a sentence in the documents is
enough to close a defect, while what the code does has not changed.** They were told so: a limit that the README states
is not a defect. Six defects are few, and this gives no verdict. It is why the first half counts "documented" apart from
"corrected".

The table shows one more thing: on `hash_bucket` gemini-helium-high says no three times to the scripts of part 6, and
yes twice of three to those of three new reviews, on the same version. The script that carries a claim weighs too.

## What this does not show

1. **Not how many failures a user meets.** The cases come from reviews, not from use.
2. **"Corrected" is as wide as the cases are.** A defect with one case is corrected when that one case passes: 4 of the
   28 have only one. The second half shows it: four of the 28 still fail on 2.0.6 in another form.
3. **Two libraries, both ours,** and the fixes were written by the project that wrote the code. The second half is on
   one of them, with one model as reader and one kind of review.
4. **No person judged a defect.** The 42 of part 6 and the votes of the second half are those of the same two AI judges,
   with the limits told in part 6.
5. **Not independent.** The agent that wrote this text maintains the library and wrote its fixes. The outcomes of the
   first half were given by the project's reviewer agent. In the second half that agent kept the key and made the
   groups, and so did, apart, an agent of another family (Codex); two models of two other families judged.

## Check it yourself

```
python3 -m venv venv
venv/bin/python -m pip install numpy==2.5.5
venv/bin/python -m pip install --no-deps --target lib-2.0.6 zerda-vector-memory==2.0.6
venv/bin/python cases/part-7/run_cases.py lib-2.0.6 2.0.6
venv/bin/python cases/part-7/run_new_cases.py lib-2.0.6 2.0.6
```

The script runs the 398 cases of part 6 and compares each exit with the [table](data/part-7/cases.tsv); it takes 2.0.4
and 2.0.5 too. The second script does the same with the 217 cases of the new reviews and [their
table](data/part-7/new_cases.tsv), on 2.0.6 or 2.0.4. [`recount.py`](data/part-7/recount.py) counts the exits and the
outcomes of the first half from the tables (expected output: [`recount_output.txt`](data/part-7/recount_output.txt)),
and [`recount_reviews.py`](data/part-7/recount_reviews.py) the counts by each judge, from [every
vote](data/part-7/new_votes.tsv) (expected output:
[`recount_reviews_output.txt`](data/part-7/recount_reviews_output.txt)).

What cannot be redone from these files: why a sentence of the documents is enough to call a defect "documented". The
sentence is named, defect by defect, in the [table](data/part-7/outcomes.tsv). Nor why a case belongs to a group, and
why a judge said yes or no: the reasons are not published.

## The series in one page

If you read only one page of the seven, read this.

| Part | What it taught |
|---|---|
| [1. What a reviewer agent changed](part-1-what-a-reviewer-changed.md) | With a reviewer before delivery, fixes to the production system went through more rounds of correction. Whether fewer defects follow, that record could not say. |
| [2. What the reviewer flagged](part-2-what-the-reviewer-flagged.md) | Almost nine in ten defects with an agreed outcome were closed as fixed in the review letters. "Closed" is a word in a letter until somebody runs the code. |
| [3. Cross-family critiques](part-3-cross-family-critiques.md) | Two readers agree on what was done about a finding, and much less on what kind of finding it is. Count outcomes, not types. |
| [4. More readings, same rule](part-4-more-readings-same-rule.md) | After three rounds of critique, short reviews still found 17 defects. Ask every finding for a case that fails. |
| [5. Eighteen reviews before a release](part-5-eighteen-reviews-before-a-release.md) | A rule written in advance can still see a difference where there is none. First check what the rule reports when you split runs made the same way. And review the fixes: one had opened a hole. |
| [6. A second AI review](part-6-a-second-ai-review.md) | Both kinds of second reader added defects that the judges accepted. Which reader looks better can depend on who judges: use two judges and say where they part. |
| 7. After the fixes | In the published cases, the declared fixes held. Fourteen of the 42 defects were not fully corrected: one in part, eight only documented, five left as they were. A new review found fewer defects, and more than three on average: a fix can satisfy every case and still leave the defect. Review again after fixing. |

**How we do a review now, after all seven:**

1. Decide who says what a defect is, and by which rule, before anybody counts.
2. Accept a finding only with a case: a script that fails while the defect is there.
3. Have the review read again by somebody else. Expect new defects, and some wrong ones.
4. Review the fixes like any other code. They are the newest code there is.
5. Write the answer to each defect with one of four words: corrected, in part, documented, left. Do not say "closed".
6. At the next release, run all the old cases again. It takes about a minute. Then have the code reviewed once more: old
   cases do not see another form of the same defect.
7. Do not read an empty list as "no defects". It says that this review, with this time and this judge, found nothing
   more.

These steps are advice drawn from the seven parts, not a result of one of them.

## Where this ends

We started by asking what changes when one AI agent reviews the work of another. Seven parts later, we work by this: **a
review is worth what you can run again.**

All 22 code fixes declared for version 2.0.5 held in the published cases through 2.0.6. Then all fifteen fresh reviews
of 2.0.6 found one of those defects again, in another form, and three more that the cases called corrected came back the
same way. The script shows whether that behaviour is gone. The next review shows what the script could not see.

We did this on our own code: a [reasoning engine](https://github.com/zerdastudio/circle-kingdom), a [model
router](https://github.com/zerdastudio/llm-router) and a [memory library](https://github.com/zerdastudio/vector-memory),
all public. We published what came back. The cases are here: run them, and if you find something we missed, [open an
issue](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).

The series ends here. The work does not.
