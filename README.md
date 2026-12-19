# Reviewing the work of AI agents: three case studies from one production system

*By Daniel Accatino · Zerda Studio*

One developer builds a production multi-agent system with AI coding agents. Since mid-October 2026 a reviewer agent
stands between the author agent and delivery. These three case studies count what that review does, each on the
project's own record: release notes, letters between the agents, critiques.

They share a method. The rules for counting were written before the results were seen. The readers worked alone,
and where two read the same material their agreement is reported. The numbers were recounted by a second executor
with a program of its own, and each case says what it could not recount. What a case could not conclude is written
next to what it found.

## Part 1. [What a reviewer agent changed, and what it did not](part-1-what-a-reviewer-changed.md)

*157 deliveries of one developer's AI agents, from July to November 2026.*

On fixes to the production system, the 14 delivered after a reviewer agent was placed before delivery went through 17
recorded correction rounds (12 of the 14 had at least one); the 20 delivered before that have a record (of 22) went
through 6 (5 of the 20). On defects found in the 14 days after delivery, the study could not tell the two periods
apart: no test passed its threshold.

The same material answers a second question, on two models reading the same notes: Fable left out 41 of the 884 items
in the merged record and Opus 120; Opus had fewer items rejected and was faster on every batch.

**Its limit:** these are recorded rounds, on one project with one developer and one reviewer. More rounds is not
better work.

## Part 2. [What the reviewer flagged](part-2-what-the-reviewer-flagged.md)

*949 defects in 529 review letters between two AI agents.*

Of the 834 defects with an agreed outcome, 738 (88%) were fixed and closed by the reviewer; 545 of the 883 defects
seen by both readers (62%) were in letters that did not stop the delivery.

**Its limit:** reviewer, author and readers are models of one vendor. Counting flagged defects says how many were
real, not how many were missed.

## Part 3. [Cross-family critiques on technical assets](part-3-cross-family-critiques.md)

*33 critiques on 8 technical assets, by critics of four model families.*

On the same 12 critiques, two readers of different families agree on what the author did with a finding (kappa 0.92)
but not on what kind of finding it is (kappa 0.50): outcomes can be compared across families, within the exclusions
and limits; types cannot. The case does not attribute any difference to the model family.

**Its limit:** the family cannot be separated from the asset, the task and the date. The 0.50 is 0.49 once one wrong
pair is corrected (limit 8 of the case).

## How the parts connect

Part 1 asks what changes in the record when a reviewer comes in. Part 2 reads the reviewer's letters of the same
weeks: were the reviewer's defects real, and were they fixed? Part 2's limit is the single vendor, and part 3 looks at
critics of other families.

An earlier, shorter count looked at the reviewer's letters rather than at the defects in them (476 verdicts, 66 that
sent the work back). It stays where it is, as the way into the profile; part 2 says how the two counts differ.

## What the series does not claim

- No «first» and no «only».
- Nothing on sales or on cost.
- Not «fewer defects in production»: part 1 could not conclude that.
- Not «faster», and not «formations of agents are better».
- Not a contest between models. The comparison in part 1 holds for one extraction task on one body of material.

## Data

Each part publishes tables ([part 1](data/part-1/), [part 2](data/part-2/), [part 3](data/part-3/)), with no
file names and no quotes, and a script that recounts from them the numbers of
its headline: the rounds and the model comparison for part 1, the defects and their outcomes for part 2, the
agreement between the two readers for part 3. Each part says what its tables cannot recount. The letters, chats and
critiques behind the counts stay private.
