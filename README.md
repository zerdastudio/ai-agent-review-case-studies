# Reviewing the work of AI agents: seven case studies from one multi-agent project

*By Daniel Accatino · Zerda Studio*

AI agents write code, and other AI agents review it. What does the review really change? Seven case studies follow one
multi-agent project from the first review letters to the code after the fixes. In the last one, all 22 code fixes
declared for one release held in the published cases, and fifteen fresh reviews found other forms of four defects that
those cases called corrected.

**Start with [part 7](part-7-after-the-fixes.md)** for the results and [the way we review
now](part-7-after-the-fixes.md#the-series-in-one-page). The published tables can be recounted, and the 846 published
cases can be run again. The series is complete.

## In short

- **With a reviewer before delivery, fixes to the production system went through more rounds of correction.** Almost
  nine in ten of the defects with an agreed outcome were closed as fixed in the letters (parts 1 and 2). Whether fewer
  defects follow, part 1 could not tell. Two readers agree on what was done about a finding, and much less on what kind
  of finding it is (part 3).
- **Reviews find real defects, also in code already reviewed.** After three rounds of critique, twelve short reviews
  still found 17 defects (part 4). In a library whose latest fixes had passed four rounds, eighteen found 37 (part 5).
- **A second reading finds more.** Fifteen reviews were each read again by another agent: one launch added between 4 and
  6 defects on average, whichever agent it was (part 6).
- **Most of the defects were fixed, and the fixes were checked by running the cases again.** All 17 of part 4 and all 37
  of part 5 are gone from the public releases. Of the 42 of part 6, 28 are gone from their cases, and the other 14 are
  listed one by one (part 7).
- **Fixed code should be reviewed again.** New reviews of the fixed library found fewer defects than reviews of the old
  one, 3.33 against 8.27 on average by one judge and 3.40 against 9.40 by the other. They still found some, and four
  were defects we had called corrected, in another form (part 7).
- **Decide first who says what a defect is.** Which reviewer looks better can depend on who judges (part 6), and a rule
  written in advance can see a difference where there is none (part 5).

What the numbers cannot say is in one place, [Limits](#limits).

**Who this is for:** people who put AI agents to work on code and wonder whether a second agent should review the first.
What can be reused: the way of counting, the tables and scripts, and the cases.

## The seven parts

| Part | What was read | What you can check |
|---|---|---|
| [1. What a reviewer agent changed, and what it did not](part-1-what-a-reviewer-changed.md) | 157 deliveries, each with its release note | the tables |
| [2. What the reviewer flagged](part-2-what-the-reviewer-flagged.md) | 949 defects in 529 review letters | the tables |
| [3. Cross-family critiques on technical assets](part-3-cross-family-critiques.md) | 33 critiques by four model families | the tables |
| [4. More readings, same rule](part-4-more-readings-same-rule.md) | twelve reviews of a public reasoning engine | the tables and 26 cases |
| [5. Eighteen reviews before a release](part-5-eighteen-reviews-before-a-release.md) | eighteen reviews of a library | the tables and 205 cases |
| [6. A second AI review](part-6-a-second-ai-review.md) | fifteen reviews, each read again twice | the tables and 398 cases |
| [7. After the fixes](part-7-after-the-fixes.md) | the cases of parts 5 and 6 on the later versions, and thirty new reviews | the tables and 217 cases |

One developer builds the project with AI coding agents. It is private: its record is not published, and the main counts
can be redone from the public tables. Three parts of it are public:
[circle-kingdom](https://github.com/zerdastudio/circle-kingdom), the reasoning engine of part 4,
[zerda-llm-router](https://github.com/zerdastudio/llm-router), the library of part 5, and
[zerda-vector-memory](https://github.com/zerdastudio/vector-memory), that of part 6; part 7 goes back to both libraries.
Since mid-October 2026 a reviewer agent stands between the author agent and delivery. Parts 1 to 3 count what that
review does on the project's own record (release notes, letters between the agents, critiques); parts 4 to 7, on its
code.

### How they connect

Part 1 asks what changes in the record when a reviewer comes in. Part 2 reads the reviewer's letters of the same weeks:
were the reviewer's defects real, and were they fixed? In part 2 reviewer and author are models of one vendor, and part
3 looks at critics of other families. Part 4 asks what is still missed: after the critics, what do more short readings
find when each is held to the reviewer's own rule, no finding without a case that fails? Part 5 turns to the measure
itself: what does a rule fixed in advance say when nothing has changed, and who reads the cure? Part 6 has the review
itself read again, and asks what in the answer depends on who judges. Part 7 goes back to the code: what did the fixes
change, and what does a new review still find?

An earlier, shorter count looked at the reviewer's letters rather than at the defects in them (476 verdicts, 66 that
sent the work back). It stays where it is, as the way into the profile; part 2 says how the two counts differ.

## What each part found

### Part 1. [What a reviewer agent changed, and what it did not](part-1-what-a-reviewer-changed.md)

*157 deliveries of one developer's AI agents, each with its release note, from July to November 2026.*

On fixes to the production system, the 14 delivered after a reviewer agent was placed before delivery went through 17
recorded correction rounds (12 of the 14 had at least one); the 20 delivered before that have a record (of 22) went
through 6 (5 of the 20): 0.91 rounds more per fix (95% interval 0.45 to 1.39). On defects found in the 14 days after
delivery, the study could not tell the two periods apart: no test passed its threshold.

The production system is one part of the project, the one that turns orders into finished tasks. Of the 157 deliveries,
84 are fixes, and 36 of those are fixes to the production system alone: 22 before the reviewer and 14 after. Two of the
22 have no record of their rounds, which leaves 20. It is the only group where the study calls a difference.

The same material answers a second question, on two models reading the same notes: Fable left out 41 of the 884 items in
the merged record and Opus 120; Opus had fewer of its own items rejected by the merge and was faster on every batch.
Fable's sheet was the base of the merge and Opus judged it: both are limits of that comparison.

### Part 2. [What the reviewer flagged](part-2-what-the-reviewer-flagged.md)

*949 defects in 529 review letters between two AI agents.*

Of the 834 defects with an agreed outcome, 738 (88%; 95% interval 84% to 92%) were fixed and closed by the reviewer; 545
of the 883 defects seen by both readers (62%; 54% to 70%) were in letters that did not stop the delivery.

"Fixed" means the reviewer closed the defect in a letter: it measures the review process, not the quality of the fix.

### Part 3. [Cross-family critiques on technical assets](part-3-cross-family-critiques.md)

*33 critiques on 8 technical assets, by critics of four model families.*

On the same 12 critiques, two readers of different families agree on what the author did with a finding (kappa 0.92, 95%
interval 0.84 to 0.98) but not on what kind of finding it is (kappa 0.50, 0.35 to 0.62): outcomes can be compared across
families, within the exclusions and limits; types cannot. The case does not attribute any difference to the model
family.

### Part 4. [More readings, same rule](part-4-more-readings-same-rule.md)

*Twelve short AI reviews of one step of a public reasoning engine, after three rounds of critique.*

Twelve runs by three Claude models, at most ten minutes each and 21.45 dollars in all, wrote 42 failing cases, each
exiting 1 on the code its run read (one showed a wrong docstring, not a code defect), and found 17 defects not yet
fixed. 15 were already in the code the two critics had read, and the critics had never reported 13 of those. 13 of the
17 were found by one model only. All 17 are fixed in the public release; the 26 cases that prove them are published, and
each exits 0 on it (one with a two-line adaptation).

### Part 5. [Eighteen reviews before a release](part-5-eighteen-reviews-before-a-release.md)

*Eighteen short AI reviews of one library before its release, and a rule written before them.*

Eighteen runs by four Claude models, 28.68 dollars in all as the command-line tool declares them, left 203 confirmed
cases of 37 distinct defects in a library whose latest fixes had passed four rounds of review. 24 are cured in the
release; the other 13, open in it, are cured in version 2.1.2. The runs were to say whether a loop that stops at the
first call that leaves the review folder unchanged costs less and finds the same: it never had to stop. The rule written
in advance still said "does not hold" for one model and "changes nothing" for the other; split in every possible way,
the six runs of each model, all made the same way, get "does not hold" in 31 splits of 40 (a count on these runs, not an
error rate). One of the cures let a role spend 5.00 dollars on a cap of 0.10, and the critique of the cures found it
before the release; another fault passed three rounds of that critique, and a different reviewer found it.

### Part 6. [A second AI review](part-6-a-second-ai-review.md)

*Fifteen AI reviews of one library, each read again by a second Claude and by a Codex.*

On average, a first review had 8 or 9 accepted defects, by one judge or the other, and one launch of a second reader
added between 4 and 6 more, whoever it was. With one launch each, neither of the two judges' votes shows a difference
between the second readers. When a Codex stopped by its provider's filter was launched again, one judge's votes say that
the Codex added more and the other's show no difference. The 398 cases are published, with the version of the library
they were written on.

### Part 7. [After the fixes](part-7-after-the-fixes.md)

*The published cases of parts 5 and 6, run again on the versions that came after, and thirty new reviews.*

Of the 42 defects that part 6 accepted, 28 no longer show in any of its published cases, one is gone in part, eight are
only documented and five are as they were. In those cases every fix declared in the code held. On the library of part 5
the old cases show none of the 37 defects on the four versions from 2.1.2 to 2.1.5.

Then the review was done again, fifteen times on the old code and fifteen on the fixed one. By both AI judges a review
of the fixed code finds fewer defects: on average 3.33 against 8.27 for one, 3.40 against 9.40 for the other. It still
finds some: four defects that the published cases call corrected came back in another form, and five new ones were
accepted by at least one judge.

## The method they share

The rules for counting were written before the periods or the groups were compared; where a number comes from a variant
added later, the case says so. The readers worked alone, and where two read the same material their agreement is
reported. The numbers were recounted with a second program by the recounter (the reviewer agent itself), and each case
says what could not be recounted. What a case could not conclude is written next to what it found.

## Check it yourself

Each part has a folder with its tables and one script (two in part 7), standard library only. They were run on Python
3.12 and 3.14, and take a few seconds each.

```
python3 data/part-1/recount.py    # expected output: data/part-1/recount_output.txt
python3 data/part-2/recount.py    # expected output: data/part-2/recount_output.txt
python3 data/part-3/recount.py    # expected output: data/part-3/recount_output.txt
python3 data/part-4/recount.py    # expected output: data/part-4/recount_output.txt
python3 data/part-5/recount.py    # expected output: data/part-5/recount_output.txt
python3 data/part-6/recount.py    # expected output: data/part-6/recount_output.txt
python3 data/part-7/recount.py    # expected output: data/part-7/recount_output.txt
python3 data/part-7/recount_reviews.py    # expected output: data/part-7/recount_reviews_output.txt
```

A case shows a behaviour and exits 1 while it is there. Whether it is a defect is another question, and the tables
answer it. Part 4 also publishes the 26 failing cases of its 17 defects, with a script that runs them on a clone of the
public release ([cases/part-4](cases/part-4/)). Part 5 publishes all 205 cases of its runs, with a script of the same
kind ([cases/part-5](cases/part-5/)), and part 6 all 398 ([cases/part-6](cases/part-6/)). [Part 7](cases/part-7/) runs
those 398 on three versions of the library, and the 217 cases of its new reviews on two. These need numpy.

### What the tables hold

Each part publishes tables ([part 1](data/part-1/), [part 2](data/part-2/), [part 3](data/part-3/), [part
4](data/part-4/), [part 5](data/part-5/), [part 6](data/part-6/), [part 7](data/part-7/)), with no quotes (but for the
sentences of the public library in part 6) and, but for the names of the cases in parts 5, 6 and 7 and of the library's
files, no file names, and a script that recounts from them the numbers of its headline: the rounds and the model
comparison for part 1, the defects and their outcomes for part 2, the agreement between the two readers for part 3, the
runs, cases and defects for part 4, the same and the verdicts of the rule for part 5, the count by each judge for part
6, the outcome of each defect after the fixes and the count by each judge for part 7. Each part says what its tables
cannot recount.

## Limits

They are here once, for the whole series; each part tells its own at length.

**What the series does not claim.** That there are fewer defects after delivery: part 1 could not tell the two periods
apart. That a defect closed in a letter was fixed well: in part 2 "fixed" is what the letters say; parts 4, 5 and 7 ran
the cases on the fixed code, and part 7 shows that a defect can pass them all and come back in another form. That one
model family, or one version of a model, reviews better than another: the comparison in part 1 holds for one extraction
task on one body of material, and parts 4 to 7 do not rank the models they ran. That the method is cheap: parts 4 and 5
report what their runs cost, and no more.

**Part by part:**

1. These are recorded rounds, on one project with one developer and one reviewer. More rounds is not better work.
2. Reviewer, author and the two main readers are models of one vendor; a third reader, from another vendor, read 64 of
   the defects again. Counting flagged defects says what happened to the ones flagged, not how many were missed.
3. The family cannot be separated from the asset, the task and the date. The kappa of 0.50 is 0.49 once one wrong pair
   is corrected (limit 8 of the case).
4. Ten minutes per run against the critics' hours, no replicas, and the runs started from the critics' request and
   design, where earlier findings are written.
5. Three runs a side, and a lever that was never put to the test.
6. One library, one model of each family, fifteen pairs.
7. Two libraries, both ours; old cases only see what a review has already seen. The new reviews are on one of the two,
   by one model and of one kind. That they would find fewer was almost decided beforehand.

**For all seven, except where a line says otherwise:**

- **No person checked a sample of the readings.** Every reader is an AI model, and so are the judge that merged the two
  readings of part 1 and the two judges of parts 6 and 7.
- **The recounter is not independent.** It is the project's reviewer agent. In part 2 it recounted the defects of its
  own letters, in part 1 it is the reviewer on the "after" side, in part 3 it wrote 4 of the 33 critiques, and in part 4
  it is the Claude critic whose missed defects the runs count. In part 5 it had passed the code the runs read, and it
  checked their cases and groups. In part 6 a second reviewer agent of the project checked the groups, gave the launches
  their random names and recounted. In part 7 the reviewer agent gave the outcomes of the first half; in the second it
  kept the key, grouped the cases, as did apart an agent of another family, and recounted. As recounter it worked from
  tables; in part 1 it also checked the merge and corrected some classes, as that part says.
- **The intervals are rough.** The 95% intervals were added after v1.0, by resampling notes, letters and critiques. The
  groups are small (14 and 20 fixes in part 1, 12 critiques in part 3), and the intervals are not corrected for the
  number of tests. Run again with two other seeds, no limit moved by more than 0.10, and no percentage by more than one
  point. In part 1 one interval and its test do not say the same thing; both are reported there. Parts 4 and 5 have no
  intervals; those of parts 6 and 7 come from their exact tests.
- **The sources stay private.** The letters, chats and critiques behind the counts are not published. A reader can
  recount every table, and cannot check how an item was classified in the first place. In part 4 the released code and
  the 26 cases of the 17 defects are public; the versions the runs read, the other cases and the critics' list are not.
  In part 5 the released code and all 205 cases are public; the version the runs read is not. In part 6 that version and
  all 398 cases are public; the reviewers' lists of findings and the judges' reasons are not. Part 7 uses those cases on
  published versions. Of the 218 cases of its new reviews 217 are public, and the one left out, which our own mask had
  made, is told in the text; the reviews themselves and the judges' reasons are not.

## Words used

- **author, reviewer**: two AI agents. The author builds; the reviewer checks a delivery before it goes out.
- **letter**: a text file one agent leaves for another in a fixed folder. Deliveries, verdicts and corrections travel as
  letters.
- **delivery, release note**: a delivery is a finished piece of work; each ends with a release note, the unit of part 1.
- **round**: a new version of the same delivery, sent after the first was checked and before the release. In parts 4 and
  5 the first version and its check are a round too.
- **defect** (part 2), **finding** (part 3): one fault or requested change raised in a review letter or in a critique.
  In parts 5, 6 and 7 a defect is a group of cases that show the same mechanism; in parts 6 and 7 it is accepted when a
  judge says so.
- **reader**: an AI model that reads the record and writes down what it finds, by fixed rules. A **pair** is the same
  item as two readers recorded it.
- **merged record**: in part 1, the two readers' items put together by a third agent, each one checked by its quote.
- **recounter**: the agent that recounts the numbers with a second program.
- **critic** (parts 3 and 4): an agent that reads a design or code and writes what is wrong with it.
- **second reader** (part 6): an agent that gets a finished review, says which of its findings hold, and looks for what
  it missed. A **pair**, there, is the two second readers of one first review.
- **judge** (parts 6 and 7): a model that says, without knowing who found it, whether a behaviour is a defect.
- **launch** (part 6): one start of a reviewer; a Codex stopped by its provider's filter has a second one.
- **run** (parts 4 and 5): one reading of the code led by one model, sometimes with subagents, at most ten minutes, that
  leaves its failing cases.
- **lever** (part 5): a change to how a review is run, tried to spend less for the same findings.
- **cure** (part 5): the fix of a defect the runs found, written after them; the "fixes" of 2.1.1 are the changes the
  runs read.
- **failing case**: a script that runs the real code and exits 1 while the defect is there, 0 once it is fixed.
- **kind**: the type of work of a delivery (fix, build, change and others).
- **formation, squad**: a group of agents with fixed roles; a squad is one named formation.
- **fingerprint**: the SHA-256 of a file, used to say exactly which version a text is about.
- **Cohen's kappa**: agreement between two readers beyond what chance would give; 1 is full agreement, 0 is chance.

## Versions

- **v1.0**: the three parts, their tables and their scripts.
- **v1.1**: 95% intervals added to the three scripts and to the texts. No number of v1.0 changed.
- **v1.2**: part 4, with its tables, its script and its 26 cases. No number of v1.1 changed.
- **v1.3**: part 5, with its tables, its script and its 205 cases. No number of v1.2 changed.
- **v1.4**: part 5 says that version 2.1.2 of the library cures the 13 defects it had left open, and how to check it. No
  number of v1.3 changed.
- **v1.5**: part 6, with its tables, its script and its 398 cases. No number of v1.4 changed.
- **v1.6**: part 7, the last, with its tables, its two scripts and the 217 cases of its new reviews. The README is in a
  new order, and part 3 no longer calls the recounter independent. No number of v1.5 changed. The series ends here.

## License

The texts, the tables and the expected outputs are © 2026 Daniel Accatino, under [Creative Commons Attribution 4.0
International](LICENSE) (CC BY 4.0): they can be copied and adapted, with credit. The recount scripts of the seven
parts, and the cases of parts 4 to 7 with the scripts that run them, are under the [MIT license](LICENSE-CODE).
[`CITATION.cff`](CITATION.cff) says how to cite the series.
