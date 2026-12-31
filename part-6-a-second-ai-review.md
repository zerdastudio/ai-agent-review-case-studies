# A second AI review: what it adds, and what depends on the judge

*By Daniel Accatino · Zerda Studio*

*Part 6 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 2: ["What the reviewer flagged"](part-2-what-the-reviewer-flagged.md). Part 3: ["Cross-Family Critiques on Technical Assets"](part-3-cross-family-critiques.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md). Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

Fifteen reviews of one library, written by Claude, were each handed to two second readers: another Claude and a Codex.
Each second reader checked the review and looked for what it had missed.

## In short

- **A second reading found more defects, whoever did it.** On average, a first review had 8 or 9 accepted defects, by
  one judge or the other, and one launch of a second reader added between 4 and 6 more.
- **Which second reader adds more depends on who judges, and this case does not settle it.** With one launch each: no
  difference shown, by either of the two judges. Three of the fifteen first launches of Codex were stopped by the
  provider's filter. With those three launched again, one judge's votes said that the Codex added more; the other's
  showed no difference. Three later readings by agents of the project did not all agree, and do not settle it either.
- **Read it with its limits:** one library, our own; one model of each family; fifteen pairs; no person judged the
  defects.

## The question

Part 4 and part 5 counted what more short reviews find. Here the second review starts from the first. A Claude has
reviewed a library; somebody is going to read that review again, check it and complete it. **Does a Codex add more
than another Claude?** There are two questions in it, and each has its own answer:

1. with one launch each;
2. when a Codex stopped by its provider's filter is launched once more, as somebody who uses it would do.

The library is [zerda-vector-memory](https://github.com/zerdastudio/vector-memory) 2.0.4, as published on PyPI: the
long-term memory of an agent in one SQLite file.

## What was done

**The first reviews.** Fifteen, by Claude (`claude-opus-5-6` in Claude Code 2.1.357), all with the same task. A
finding counts only with a case: a script that runs the real code and exits 1 if what it shows is there, 0 if it is
not.

**The second reviews.** Each first review went, unchanged, to one more Claude, the same model in a new session, and to
one Codex (`gpt-6.2-sol` in Codex 0.166.0). Both had the same text, the same effort setting (`high`) and the same
time: a launch is one session and then, while less than six minutes have passed since the launch began, a new session
told to go on; everything ends at about nine. The text did not say who had written the first review. Each wrote, for
every case of the first review, keep or drop; then it looked for defects the first had missed, each with a case of its
own.

**The filter.** OpenAI's filter stopped 3 of the 15 first launches of Codex, after 6, 69 and 258 seconds. A stopped
launch counts with what it left. Each of the three was launched once more, and none of those was stopped. No launch of
Claude was. Three launches of Codex were cut by the time limit, one of them a new launch; they count with what they
left.

**From cases to defects.** The 48 launches left 398 cases, and every one exits 1 on 2.0.4. Cases with the same
mechanism are one defect: as a rule, one small change turns them all green and leaves the others red. That gave 50
candidate defects. The agent that grouped them worked under random names, without knowing which reader had written
what; the groups were frozen before the names were opened.

**Is it a defect? Two judges.** Neither is of a family compared here: `k3.1-pro` (Kimi) for the verdict, and
`gemini-helium-high` (Gemini) beside it. Each saw up to three cases of every group, without names, in three separate
sessions, and accepts a defect with at least two yes. Their rule: it is a defect if the behaviour contradicts the
README, the changelog or a docstring, or does one of the harms listed in the task (a text lost, a wrong result, a
store left stuck, an error other than the one promised); it is not one if the README states it as a limit or a choice,
if a test asserts it on purpose, or if it is an input that nothing promises to check and no such harm follows. Four
behaviours that the README states openly were mixed in as false claims: both judges refused all four, every time.

**The rule, written before any review was opened.** For each pair: the accepted defects that the second Codex adds to
the first review, minus those that the second Claude adds. The test is exact: if the two readers were the same, each
of the fifteen differences could as well have the other sign, so every choice of signs is tried, and p is the share of
those choices that gives a difference at least as large, either way; the intervals below hold the differences that the
same test does not refuse. At p of 0.05 or less one reader "adds more"; above it, "no difference shown", which does
not mean that the two are the same. Part 5 ended by advising to try a rule before using it. This one was tried first,
on reviews drawn from earlier runs: where there was nothing to find, it named a difference about 3 times in 100.

## What came out

Defects that a second reader adds to a first review, on average:

| Question | Judge | A Claude adds | A Codex adds | Codex minus Claude (95% interval) | p | By the rule |
|---|---|---:|---:|---|---:|---|
| 1. One launch each | **k3.1-pro** | 5.13 | 6.00 | +0.87 (-1.10 to +2.75) | 0.39 | **no difference shown** |
| | gemini-helium-high | 4.93 | 4.00 | -0.93 (-2.65 to +0.75) | 0.31 | no difference shown |
| 2. A stopped Codex launched again | **k3.1-pro** | 5.13 | 7.27 | +2.13 (+1.00 to +3.20) | 0.002 | **a second Codex adds more** |
| | gemini-helium-high | 4.93 | 5.07 | +0.13 (-1.00 to +1.30) | 0.91 | no difference shown |

The judge of the verdict was named in advance. The answer to the second question would be another one with the other
judge, so it is not an answer about the readers alone. The two questions look at the same fifteen pairs: they are not
two proofs.

- **With k3.1-pro, the answer to the second question does not come only from having more launches.** Counting only the
  last launch of each Codex, one against one, k3.1-pro still gives +2.00 (p 0.002), and gemini-helium-high the same
  +0.13.
- **Pair by pair, with the new launches:** by k3.1-pro's votes the Codex is ahead in 11 pairs, the Claude in 1, and 3
  are even; by gemini-helium-high's, 5, 8 and 2.
- **The filter weighs on the first question, and can decide it.** By k3.1-pro's votes, the three stopped launches
  found 1.33 accepted defects on average; the other fifteen launches of Codex, the three new ones included, 7.73.
  Leave out the three pairs whose first Codex was stopped, and k3.1-pro's votes give "a second Codex adds more" on the
  first question too (+2.25, p 0.004), while gemini-helium-high's still show no difference (+0.17, p 0.90). The design
  did not ask for this count: we looked at it afterwards.
- **With all 50 candidates accepted,** a count that the design did ask for, no difference is shown on the first
  question (+1.00, p 0.43), and "a second Codex adds more" on the second (+2.60, p 0.004).

**Why the judges disagree.** k3.1-pro accepts 39 of the 50, gemini-helium-high 30, and both accept 27. Eight of those
that only k3.1-pro accepts were found by Codex and by no Claude, and they move the count.

### Beside the count

First launches; each cell gives k3.1-pro, then gemini-helium-high.

| | Second Claude | Second Codex |
|---|---:|---:|
| defects added, in all | 77 / 74 | 90 / 60 |
| its own findings that are no defect | 13 / 16 of 108 | 15 / 45 of 114 |
| wrong findings of the first review that it dropped | 6 of 25 / 5 of 10 | 4 of 21 / 4 of 8 |
| real defects of the first review that it dropped by mistake | 4 of 128 / 5 of 143 | 8 of 110 / 8 of 123 |

- **Neither cleans the first review well.** At least half of the wrong findings stayed, and both threw away some real
  defects. The two Codex stopped earliest said nothing on 22 findings, which are left out of their column.
- **Time:** the median first launch took 416 seconds for a Claude and 523 for a Codex.

### Three more readings, and why none of them settles it

Agents of the project also read the defects again, three times. The count made with the first reading, which had
errors, said that a second Claude adds more with one launch each; the other two showed no difference on either
question. None of them is the result; here is what each one gave, and why.

They read the 42 defects accepted by at least one judge, after the count, against the code and the documents of the
library:

| Reading | Yes, of 42 | 1. One launch each | Verdicts that change it, each on its own | 2. A stopped Codex launched again | Verdicts that change it, each on its own |
|---|---:|---|---:|---|---:|
| first: the maintainer of the library | 28 | -1.60, p 0.016: a second Claude adds more | 9 | -0.80, p 0.07: no difference shown | 9 |
| second: the maintainer, after reading its 14 "no" again | 33 | -0.87, p 0.30: no difference shown | 0 | +0.20, p 0.73: no difference shown | 1 |
| blind: three new agents | 28 | +0.13, p 0.93: no difference shown | 0 | +1.07, p 0.076: no difference shown | 10 |

None of these settles the question, for one reason: the design, written before the runs, had only the two judges.
These readings came later, and it was decided to leave them out of the result after seeing what each of them gave.

- **The first** is by an agent on `claude-opus-5-6`, the same model as one of the two reviewers. It had seen the
  judges' votes, it knew that eight of the defects had been found by Codex and by no Claude, and it followed a rule of
  its own.
- **The second** corrects it. The project's reviewer found two "no" that the README contradicted; the maintainer read
  its 14 "no" again and changed five, already knowing that those two were enough to change the answer to the first
  question. The 28 "yes" were not read again, so this reading could only add.
- **The blind one** is by three agents on `claude-sonnet-5-6`, 14 defects each, one verdict for each defect, without
  votes, authors or earlier verdicts. They are Claude too. They work in the project and got its instructions and the
  index of its notes: nothing there spoke of votes, verdicts or results, but they knew that the library is ours. Their
  [rule](data/part-6/blind_rule.md) was written by the maintainer after the first two counts, and differs from the
  maintainer's and from the judges'. They agree with the second reading on 31 of the 42; two readings with as many yes
  and no, placed at random, would agree on about 25. They called themselves sure on 15.
- **One verdict can be enough.** In the second reading a yes to `late_error` alone gives "a second Codex adds more" on
  the second question. The README says that a call still at work when the store closes finishes or raises
  `StoreClosed`; its table allows `EmbeddingError` for `remember` and `recall`, and that is what comes out. It was not
  decided again, because what it would change was already known.
- **The eight defects that no judge accepts were not read again,** and count as "no" in all three readings. Judged in
  all the 256 possible ways, they change the first reading's answer to the first question in 139, and the blind one's
  answer to the second question in 131.
- **The filter is enough too.** Without the three pairs whose first Codex was stopped, the first reading's answer to
  the first question becomes "no difference shown" (-0.75, p 0.12), and the blind one's "a second Codex adds more"
  (+1.25, p 0.047).

### Does each reader find what the other does not?

Yes, some: each kind of second reader added defects that the other did not, by the judges' votes and in all three
readings. Among the defects added by the second readers, fifteen a side:

| Added by | Accepted by at least one judge | Yes in the first, second and blind reading |
|---|---:|---:|
| a second Claude only | 10 | 7, 9, 6 |
| a second Codex only | 14 | 5, 8, 9 |
| both | 14 | 12, 12, 10 |

## What version 2.0.5 does about the 42

[Version 2.0.5](https://github.com/zerdastudio/vector-memory/releases/tag/v2.0.5) was published after the count, on
the first reading of the maintainer. It does not treat them all alike:

- **22 are cured in the code.** Among them: a text that the provider always refuses stopped the move of all the
  memories after it, however often it was run again; after a close and a change of folder, a relative path opened
  another file, empty.
- **2 get a warning in the log, and the behaviour stays:** another model that answers behind the same name
  (`openai_other_model`), and an endpoint that ignores the size asked for (`openai_dimensions`).
- **5 are cured with words only,** in the README, a docstring or a message: `readme_signature`, `moved_same_text`,
  `update_interval`, `calibrate_merge_alone`, `open_waiter`.
- **13 are left as they were,** because the maintainer's first reading had said no to all thirteen; its reasons, as
  they stand after its second reading, are in [`readings.tsv`](data/part-6/readings.tsv).

Two words of the library: the stamp is the name that an embedder gives to its model, kept beside each vector; a
reembed moves the memories to another embedder.

At least one later reading said yes to seven of those thirteen. They are still there in 2.0.5, and whoever uses the
library should know them:

- `partial_space` (second reading): while a reembed to another size under the same stamp is under way, or after it has
  stopped, recall with the new embedder raises EmbeddingError as long as most memories are still in the old space, and
  does not find those already moved. Running the reembed until it ends puts it right.
- `cohere_overflow` (second and blind): a score from Cohere that is too large raises OverflowError instead of
  ValueError.
- `joiner` (second and blind; only the embedder for tests): an invisible joiner or a soft hyphen splits a word.
- `hash_bucket` (second and blind; only the embedder for tests): two words can cancel out, and texts that share words
  look far apart.
- `late_error` (blind): a call under way during close raises the provider's error instead of StoreClosed.
- `calibrate_together` (blind): calibrate embeds all the texts in one batch, the store one at a time: with some models
  the distances differ.
- `float32_check` (blind): a vector of very small numbers, not zero, is refused as zero.

On 2.0.5, 249 of the 398 cases exit 0 and 147 exit 1: these show what was left as it was, or cured only with words or
a warning. Two end with an error of their own: they read a line of output that the cured command no longer prints.
Nine of the 249 are cases of defects that 2.0.5 did not set out to cure in the code. In five of the ten of
`partial_space`, the reembed now goes on past the text that stopped it, so most memories are in the new space and
recall finds them; in the other five the provider stays down, and the defect is still there. In four of
`moved_same_text`, the memory still comes back, but now with the stamp of the space it moved to, and the case looked
for the old one.

## What this does not show

1. **Not which model reviews better.** One library, one model of each family, one effort setting, fifteen pairs. The
   intervals leave room for a real difference either way on the first question.
2. **Nor that the two readers are the same.** "No difference shown" is what a test of this size can say.
3. **No person judged a defect.** The judges and the later readers are AI models. Of the 42 defects that a judge
   accepts, the judges disagree on 15, and the three later readings on 15 as well.
4. **The library is ours, and Claude had already helped to clean it.** Defects that a Claude sees easily may have been
   gone already.
5. **The groups could be drawn otherwise.** Another reader would perhaps count a few more or a few less. The table is
   public and can be redone.
6. **The names were hidden, not the style.** Who grouped the cases knew that every stopped or cut launch was a Codex,
   so a short folder said something about its author.
7. **Not independent.** The case was designed, grouped and written by one agent of the project and checked by another,
   who recounted the numbers with a program of its own. The one that wrote it, the one that recounted, the project's
   reviewer who read this text and the maintainer of the library all run on `claude-opus-5-6`, one of the two models
   compared. The one that wrote it also wrote the cures of 2.0.5. None of the four voted as a judge.
8. **The task of the judges had an unclear sentence** on where to write the answers. One run in 21 of each judge wrote
   them in the wrong folder and was done again once; only the new answers count.
9. **A silent change of model cannot be seen.** The clients report the model asked for; none announced another one.

## What we take from it

This is advice, not a result.

- **Have a review read again.** Both kinds of second reader added defects, on code already published. This case does
  not say which kind to choose.
- **Check what the second reader says, both ways.** It brings findings that are no defect, and it drops some that are.
- **When the count depends on a judge, use two, and say where they part.** With one judge only, this piece would have
  had a clear answer to its second question, and it would have been that judge's answer.
- **Choose who decides what a defect is, and by which rule, before counting.** After the count, even an honest
  correction is made by somebody who can know where it moves the result. Choosing first avoids choosing the result; it
  does not make the problem go away. The two judges here were chosen first, and their words differ all the same.

## Check it yourself

- The library, version 2.0.4: [on PyPI](https://pypi.org/project/zerda-vector-memory/2.0.4/), or the tag `v2.0.4` of
  [its repository](https://github.com/zerdastudio/vector-memory). It is exactly the code the reviewers read. Version
  2.0.5 is the tag `v2.0.5`, commit `10d9fc7a379f`.
- The 398 cases, with a script that runs them on either version and compares each exit with the table:
  [cases/part-6](cases/part-6/).

## Data

Eight tables, a rule and a script that recounts from them the averages, intervals, p and counts of this part
([`recount.py`](data/part-6/recount.py), standard library only; expected output
[`recount_output.txt`](data/part-6/recount_output.txt)):

- [`runs.tsv`](data/part-6/runs.tsv): the 48 launches, with their pair, how they ended and how long they took.
- [`cases.tsv`](data/part-6/cases.tsv): the 398 cases, the defect each shows, and how it ends on 2.0.4 and 2.0.5.
  Three cases show two defects and have two rows: "findings" above counts rows.
- [`words.tsv`](data/part-6/words.tsv): the keep or drop of every second reader.
- [`defects.tsv`](data/part-6/defects.tsv): the 50 candidate defects, one line each.
- [`votes.tsv`](data/part-6/votes.tsv) and [`false_claims.tsv`](data/part-6/false_claims.tsv): the votes of the two
  judges.
- [`readings.tsv`](data/part-6/readings.tsv): the three later readings of the 42 defects, what 2.0.5 does about each,
  and the maintainer's reason. [`blind_quotes.tsv`](data/part-6/blind_quotes.tsv): the sentences of the library that
  the blind reading rests on, by its [rule](data/part-6/blind_rule.md).

What cannot be redone from these files: the reviews themselves, the sessions of the judges and of the later readers;
why a case belongs to a group; the trial of the rule on earlier runs; that the rules came before the runs. The
reviewers' lists of findings and the judges' reasons are not published.

## Next

Part 5 asked whether a rule can be trusted before it is used. This part asks the same of a judge. Questions on this
case: [open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).
