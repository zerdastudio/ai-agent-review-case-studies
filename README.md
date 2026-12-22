# Reviewing the work of AI agents: four case studies from one multi-agent project

*By Daniel Accatino · Zerda Studio*

One developer builds a multi-agent project with AI coding agents. The project is private: its record is not
published, and the counts here can be redone from the public tables. One part of it, the reasoning engine of part 4,
has been published since. Since mid-October 2026 a reviewer agent stands between the author agent and delivery. These
four case studies count what that review does, on the project's own record (release notes, letters between the
agents, critiques) and, in part 4, on its code.

## In short

- **What the record shows.** After the reviewer came in, a fix to the production system went through more recorded
  correction rounds before delivery (part 1). Of the defects whose outcome both readers agree on, almost nine in ten
  were then fixed and closed in the letters (part 2). Two readers of different model families agree on what an author
  did with a critic's finding, and not on what kind of finding it is (part 3). After three rounds of critique, twelve
  short AI reviews, each held to a case that fails, still found 17 defects; all 42 cases they wrote exited 1 on the
  code their run read, and one showed a wrong docstring, not a code defect (part 4).
- **What it does not show.** Fewer defects after delivery: part 1 could not tell the two periods apart. That a fixed
  defect was fixed well: "fixed" is what the letters say. That one model family reviews better than another.

**Who this is for:** people who put AI agents to work on code and wonder whether a second agent should review the
first. What can be reused: the way of counting (rules written before the comparison, readers working alone, a recount
from tables), and the tables and scripts themselves.

## The method they share

The rules for counting were written before the periods or the groups were compared; where a number comes from a
variant added later, the case says so. The readers worked alone, and where two read the same material their agreement
is reported. The numbers were recounted with a second program by the recounter (the reviewer agent itself), and each
case says what could not be recounted. What a case could not conclude is written next to what it found.

Readers and recounter are AI agents. The recounter is the project's reviewer agent, the one whose work parts 1 and 2
measure.

## Part 1. [What a reviewer agent changed, and what it did not](part-1-what-a-reviewer-changed.md)

*157 deliveries of one developer's AI agents, each with its release note, from July to November 2026.*

On fixes to the production system, the 14 delivered after a reviewer agent was placed before delivery went through 17
recorded correction rounds (12 of the 14 had at least one); the 20 delivered before that have a record (of 22) went
through 6 (5 of the 20): 0.91 rounds more per fix (95% interval 0.45 to 1.39). On defects found in the 14 days after
delivery, the study could not tell the two periods apart: no test passed its threshold.

The production system is one part of the project, the one that turns orders into finished tasks. Of the 157
deliveries, 84 are fixes, and 36 of those are fixes to the production system alone: 22 before the reviewer
and 14 after. Two of the 22 have no record of their rounds, which leaves 20. It is the only group where the study
calls a difference.

The same material answers a second question, on two models reading the same notes: Fable left out 41 of the 884 items
in the merged record and Opus 120; Opus had fewer of its own items rejected by the merge and was faster on every
batch. Fable's sheet was the base of the merge and Opus judged it: both are limits of that comparison.

**Its limit:** these are recorded rounds, on one project with one developer and one reviewer. More rounds is not
better work.

## Part 2. [What the reviewer flagged](part-2-what-the-reviewer-flagged.md)

*949 defects in 529 review letters between two AI agents.*

Of the 834 defects with an agreed outcome, 738 (88%; 95% interval 84% to 92%) were fixed and closed by the reviewer;
545 of the 883 defects seen by both readers (62%; 54% to 70%) were in letters that did not stop the delivery.

"Fixed" means the reviewer closed the defect in a letter: it measures the review process, not the quality of the fix.

**Its limit:** reviewer, author and readers are models of one vendor. Counting flagged defects says what happened to
the ones flagged, not how many were missed.

## Part 3. [Cross-family critiques on technical assets](part-3-cross-family-critiques.md)

*33 critiques on 8 technical assets, by critics of four model families.*

On the same 12 critiques, two readers of different families agree on what the author did with a finding (kappa 0.92,
95% interval 0.84 to 0.98) but not on what kind of finding it is (kappa 0.50, 0.35 to 0.62): outcomes can be compared
across families, within the exclusions and limits; types cannot. The case does not attribute any difference to the
model family.

**Its limit:** the family cannot be separated from the asset, the task and the date. The 0.50 is 0.49 once one wrong
pair is corrected (limit 8 of the case).

## Part 4. [More readings, same rule](part-4-more-readings-same-rule.md)

*Twelve short AI reviews of one step of a public reasoning engine, after three rounds of critique.*

Twelve runs by three Claude models, at most ten minutes each and 21.45 dollars in all, wrote 42 failing cases, each
exiting 1 on the code its run read (one showed a wrong docstring, not a code defect), and found 17 defects not yet
fixed. 15 were already in the code the two critics had read, and the
critics had never reported 13 of those. 13 of the 17 were found by one model only. All 17 are fixed in the public
release; the 26 cases that prove them are published, and each exits 0 on it (one with a two-line adaptation).

**Its limit:** ten minutes per run against the critics' hours, no replicas, and the runs started from the critics'
request and design, where earlier findings are written. The runs do not rank the models.

## How the parts connect

Part 1 asks what changes in the record when a reviewer comes in. Part 2 reads the reviewer's letters of the same
weeks: were the reviewer's defects real, and were they fixed? Part 2's limit is the single vendor, and part 3 looks at
critics of other families. Part 4 asks what is still missed: after the critics, what do more short readings find
when each is held to the reviewer's own rule, no finding without a case that fails?

An earlier, shorter count looked at the reviewer's letters rather than at the defects in them (476 verdicts, 66 that
sent the work back). It stays where it is, as the way into the profile; part 2 says how the two counts differ.

## Limits

Each part lists its own. These hold for all four, except where a line says otherwise:

- **No person checked a sample of the readings.** Every reader is an AI model, and so is the judge that merged the two
  readings of part 1.
- **The recounter is not independent.** It is the project's reviewer agent. In part 2 it recounted the defects of its
  own letters, in part 1 it is the reviewer on the "after" side, in part 3 it wrote 4 of the 33 critiques, and in
  part 4 it is the Claude critic whose missed defects the runs count. As recounter it worked from tables; in part 1 it
  also checked the merge and corrected some classes, as that part says.
- **The intervals are rough.** The 95% intervals were added after v1.0, by resampling notes, letters and critiques.
  The groups are small (14 and 20 fixes in part 1, 12 critiques in part 3), and the intervals are not corrected for
  the number of tests. Run again with two other seeds, no limit moved by more than 0.10, and no percentage by more
  than one point. In part 1 one interval and its test do not say the same thing; both are reported there. Part 4 has
  no intervals.
- **The sources stay private.** The letters, chats and critiques behind the counts are not published. A reader can
  recount every table, and cannot check how an item was classified in the first place. In part 4 the released code and
  the 26 cases of the 17 defects are public; the versions the runs read, the other cases and the critics' list are
  not.

## What the series does not claim

- No "first" and no "only".
- Nothing on sales. Part 4 reports what the runs it describes cost, as recorded per call at that day's prices; it is
  not a cost comparison, and not a claim that the method is cheap.
- Not "fewer defects in production": part 1 could not conclude that.
- Not "faster", and not "formations of agents are better".
- Not a contest between models. The comparison in part 1 holds for one extraction task on one body of material, and
  part 4 does not rank the three models it ran.

## Recounting the numbers

Each part has a folder with its tables and one script, standard library only. They were run on Python 3.12 and 3.14,
and take a few seconds each.

```
python3 data/part-1/recount.py    # expected output: data/part-1/recount_output.txt
python3 data/part-2/recount.py    # expected output: data/part-2/recount_output.txt
python3 data/part-3/recount.py    # expected output: data/part-3/recount_output.txt
python3 data/part-4/recount.py    # expected output: data/part-4/recount_output.txt
```

Part 4 also publishes the 26 failing cases of its 17 defects, with a script that runs them on a clone of the public
release ([cases/part-4](cases/part-4/)).

## Data

Each part publishes tables ([part 1](data/part-1/), [part 2](data/part-2/), [part 3](data/part-3/),
[part 4](data/part-4/)), with no file names and no quotes, and a script that recounts from them the numbers of
its headline: the rounds and the model comparison for part 1, the defects and their outcomes for part 2, the
agreement between the two readers for part 3, the runs, cases and defects for part 4. Each part says what its tables
cannot recount.

## Words used

- **author, reviewer**: two AI agents. The author builds; the reviewer checks a delivery before it goes out.
- **letter**: a text file one agent leaves for another in a fixed folder. Deliveries, verdicts and corrections travel
  as letters.
- **delivery, release note**: a delivery is a finished piece of work; each ends with a release note, the unit of
  part 1.
- **round**: a new version of the same delivery, sent after the first was checked and before the release.
- **defect** (part 2), **finding** (part 3): one fault or requested change raised in a review letter or in a critique.
- **reader**: an AI model that reads the record and writes down what it finds, by fixed rules. A **pair** is the same
  item as two readers recorded it.
- **merged record**: in part 1, the two readers' items put together by a third agent, each one checked by its quote.
- **recounter**: the agent that recounts the numbers with a second program.
- **critic** (parts 3 and 4): an agent that reads a design or code and writes what is wrong with it.
- **run** (part 4): one reading of the code led by one model, sometimes with subagents, at most ten minutes, that
  leaves its failing cases.
- **failing case**: a script that runs the real code and exits 1 while the defect is there, 0 once it is fixed.
- **kind**: the type of work of a delivery (fix, build, change and others).
- **formation, squad**: a group of agents with fixed roles; a squad is one named formation.
- **fingerprint**: the SHA-256 of a file, used to say exactly which version a text is about.
- **Cohen's kappa**: agreement between two readers beyond what chance would give; 1 is full agreement, 0 is chance.

## Versions

- **v1.0**: the three parts, their tables and their scripts.
- **v1.1**: 95% intervals added to the three scripts and to the texts. No number of v1.0 changed.
- **v1.2**: part 4, with its tables, its script and its 26 cases. No number of v1.1 changed.

## License

The texts, the tables and the expected outputs are © 2026 Daniel Accatino, under
[Creative Commons Attribution 4.0 International](LICENSE) (CC BY 4.0): they can be copied and adapted, with credit.
The four `recount.py` scripts, and the cases of part 4 with the script that runs them, are under the
[MIT license](LICENSE-CODE). [`CITATION.cff`](CITATION.cff) says how to
cite the series.
