# Case Study 3: Cross-Family Critiques on Technical Assets

*By Daniel Accatino · Zerda Studio*

*Part 3 of 7 in the series ["Reviewing the work of AI agents"](README.md). Part 1: ["What a reviewer agent changed, and what it did not"](part-1-what-a-reviewer-changed.md). Part 2: ["What the reviewer flagged"](part-2-what-the-reviewer-flagged.md). Part 4: ["More readings, same rule"](part-4-more-readings-same-rule.md). Part 5: ["Eighteen reviews before a release"](part-5-eighteen-reviews-before-a-release.md). Part 6: ["A second AI review"](part-6-a-second-ai-review.md). Part 7: ["After the fixes"](part-7-after-the-fixes.md).*

## 1. Question

Critics from 4 model families — Anthropic, OpenAI, Google, and Kimi — wrote critiques on technical assets. This case asks three factual questions:

1. What types of findings does each family's critic flag?
2. How many of those findings did the asset author take in the next version, and how many did the author not take?
3. When the author did not take a finding, what written reason did the author give?

This case does not judge whether any finding was right or wrong. It only records what the author did with each finding, as the author wrote it in the next version.

## 2. Material and Method

**Corpus.** The material consists of 33 critiques written between 2026-10-30 and 2026-11-20 across 8 technical assets: 11 from OpenAI, 10 from Google, 8 from Kimi, and 4 from Anthropic. Every critique file was fixed by fingerprint before reading began.

**Evidence of outcome.** The only evidence of what happened to a finding is the `## Changes from` section of the next version of the asset. For draft critiques (`v<N>draft`, 3 critiques in the set), the evidence is the `Changes from v<N-1>` section of version `v<N>`. Three critiques have no `Changes from` section (`no section`), 1 critique has no next version (`no next`), and 6 critiques have a `Changes from` section that was edited in a later version (`later = changed`).

**Unit and schema.** The counting unit is one **finding**: a specific defect, gap, or requested change raised in a critique. Critiques that pass without findings produce 0 rows. Each finding is recorded with:

- **Class** (3 values): `defect`, `note`, or `-` (neutral, when a critique does not separate defects from notes).
- **Outcome** (6 values): `taken`, `partly`, `not_taken` (with the author's written reason), `not_mentioned`, `no_record` (when the next version has no `Changes from` section), or `no_next` (when no next version exists).
- **Type** (closed list of 7 values, in the order of the first-match rule): `security`, `fact`, `test`, `missing`, `public`, `wording`, and `other`. Double cases follow that first-match rule (`security` comes first); `fact` joins "not true" and "not proven".

**Readers.** No reader reads critiques of their own model family. A third reader (Kimi family) was planned and was switched off before reading. As a result:

- Google critiques (10) have **1 reader** (the OpenAI-family reader).
- OpenAI critiques (11) have **1 reader** (the Google-family reader).
- Kimi critiques (8) and Anthropic critiques (4) — **12 common critiques** in total — have **2 readers** (both the OpenAI-family reader and the Google-family reader).

In total, the OpenAI-family reader read 22 critiques (213 rows) and the Google-family reader read 23 critiques (217 rows).

**Pairing, agreement, and recount.** On the 12 common critiques, rows from the two readers are paired first by label (matching repeated labels in file order) and then by verbatim quote within the same text block of the critique. In Section 3.1, a pair is counted as 1 **finding resolved on both outcome and type** when both readers agree on both fields; pairs that disagree on `outcome`, `type`, or both are counted apart as **unresolved pairs**, and unmatched rows are counted apart as **unpaired**. For the per-family distributions on the two-reader families, **outcomes** (Section 3.2) are counted on all pairs that agree on `outcome` (whatever the `type`), and **types** (Section 3.3) are counted on all pairs that agree on `type` (whatever the `outcome`). A deterministic counting program produced the base summary tables (Section 3.1, Section 3.4, and the single-reader rows of Sections 3.2–3.3), and the recounter (an AI agent, the project's reviewer, who also wrote the 4 Anthropic critiques) — working without opening the program — obtained every number of that program's output identically. A second deterministic command, reusing the same pairing function unchanged, produced the outcome-agreed counts of Section 3.2, the type-agreed counts of Section 3.3, and the finding-level `not_taken` reason counts of Section 3.5, and the recounter obtained them identically.

## 3. Results

### 3.1 Counted Findings per Family

Across the 33 critiques, 221 findings are counted: 138 single-reader findings (Google, OpenAI) and 83 pairs agreed on both outcome and type (Anthropic, Kimi), and 3 critiques have 0 findings (1 Google, 2 OpenAI). On the 12 double-read critiques, 59 pairs are unresolved and 8 rows are unpaired.

| Family | Critiques | Critiques with 0 findings | Readers | Counted findings (single-reader, or pair agreed on both) | Unresolved pairs | Unpaired (OpenAI-family reader) | Unpaired (Google-family reader) |
|---|---:|---:|---|---:|---:|---:|---:|
| Anthropic | 4 | 0 | 2 (OpenAI, Google) | 34 | 12 | 1 | 0 |
| Google | 10 | 1 | 1 (OpenAI) | 69 | — | — | — |
| Kimi | 8 | 0 | 2 (OpenAI, Google) | 49 | 47 | 1 | 6 |
| OpenAI | 11 | 2 | 1 (Google) | 69 | — | — | — |
| **Total** | **33** | **3** | — | **221** | **59** | **2** | **6** |

On 3 of the 49 agreed Kimi pairs, the two readers agreed on `outcome` and `type` while recording different `class` values (`defect` vs `-`).

### 3.2 Outcomes per Family

For the two-reader families (Anthropic and Kimi), outcomes are counted on pairs that agree on `outcome` (whatever the `type`), with the 5 outcome-disagreeing pairs reported apart; Google and OpenAI use single-reader findings unchanged. Findings with `no_record` or `no_next` (30 of 275 findings across all 4 families) have no recorded author decision and stay out of the outcome shares. Shares below are computed over each family's findings that have an outcome (245 findings across all 4 families), using the outcome-agreed counting command (cited in `numbers_v2.md`).

| Family | Outcome base | Findings with outcome | `taken` | `partly` | `not_taken` | `not_mentioned` | Excluded (`no_record` / `no_next`) | Outcome-disagreeing pairs (apart) |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| Anthropic | 45 (outcome-agreed pairs) | 45 | 44/45 (97.8%) | 1/45 (2.2%) | 0/45 (0.0%) | 0/45 (0.0%) | 0 | 1 |
| Google | 69 (single-reader) | 69 | 40/69 (58.0%) | 16/69 (23.2%) | 2/69 (2.9%) | 11/69 (15.9%) | 0 (1 `no section` critique had 0 findings) | — |
| Kimi | 92 (outcome-agreed pairs) | 81 | 56/81 (69.1%) | 5/81 (6.2%) | 18/81 (22.2%) | 2/81 (2.5%) | 11 `no_next` (12.0% of 92; 1 critique) | 4 |
| OpenAI | 69 (single-reader) | 50 | 42/50 (84.0%) | 5/50 (10.0%) | 3/50 (6.0%) | 0/50 (0.0%) | 19 `no_record` (27.5% of 69; 2 critiques of 1 version: 17 and 2) | — |

Apart from the table, 5 pairs on the double-read critiques disagreed on `outcome`: 1 Anthropic pair (`partly` vs `taken`) and 4 Kimi pairs (3 `partly` vs `taken`, 1 `partly` vs `not_mentioned`).

### 3.3 Types per Family (Not Compared Between Google and OpenAI)

The table below gives the `type` counts over each family's type base: pairs that agree on `type` (whatever the `outcome`) for Anthropic (35; 11 type-disagreeing pairs apart) and Kimi (51; 45 type-disagreeing pairs apart), and single-reader findings for Google (69) and OpenAI (69). Because Google critiques have only the OpenAI-family reader and OpenAI critiques have only the Google-family reader, **Google and OpenAI type distributions are given here as raw counts and are not compared against each other** (see Section 3.4).

| Family (reader) | Type base | `fact` | `security` | `test` | `missing` | `wording` | `public` | `other` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Anthropic (both, type-agreed) | 35 | 14 (40.0%) | 12 (34.3%) | 2 (5.7%) | 3 (8.6%) | 4 (11.4%) | 0 (0.0%) | 0 (0.0%) |
| Google (OpenAI-family only) | 69 | 21 (30.4%) | 22 (31.9%) | 5 (7.2%) | 12 (17.4%) | 7 (10.1%) | 2 (2.9%) | 0 (0.0%) |
| Kimi (both, type-agreed) | 51 | 19 (37.3%) | 6 (11.8%) | 14 (27.5%) | 7 (13.7%) | 4 (7.8%) | 0 (0.0%) | 1 (2.0%) |
| OpenAI (Google-family only) | 69 | 28 (40.6%) | 25 (36.2%) | 5 (7.2%) | 2 (2.9%) | 4 (5.8%) | 4 (5.8%) | 1 (1.4%) |

### 3.4 The Reader Effect and Agreement (12 Common Critiques)

On the 12 critiques read by both readers (8 Kimi, 4 Anthropic), the OpenAI-family reader recorded 144 finding rows and the Google-family reader recorded 148 finding rows.

| Dimension | Value | OpenAI-family reader (144 rows) | Google-family reader (148 rows) |
|---|---|---:|---:|
| Outcome | `taken` | 101/144 (70.1%) | 106/148 (71.6%) |
| Outcome | `not_taken` | 19/144 (13.2%) | 20/148 (13.5%) |
| Outcome | `no_next` | 11/144 (7.6%) | 13/148 (8.8%) |
| Outcome | `partly` | 11/144 (7.6%) | 6/148 (4.1%) |
| Outcome | `not_mentioned` | 2/144 (1.4%) | 3/148 (2.0%) |
| Type | `fact` | 52/144 (36.1%) | 41/148 (27.7%) |
| Type | `security` | 50/144 (34.7%) | 21/148 (14.2%) |
| Type | `test` | 18/144 (12.5%) | 54/148 (36.5%) |
| Type | `missing` | 11/144 (7.6%) | 16/148 (10.8%) |
| Type | `wording` | 12/144 (8.3%) | 11/148 (7.4%) |
| Type | `other` | 1/144 (0.7%) | 4/148 (2.7%) |
| Type | `public` | 0/144 (0.0%) | 1/148 (0.7%) |

**Pairing and agreement on the 12 common critiques:**

- **Pairs:** 142 of 150 total units (94.7%; 142 pairs + 2 unpaired OpenAI-family rows + 6 unpaired Google-family rows). Of the 142 pairs, 132 paired by label and 10 by quote (0 quotes not found).
- **Outcome agreement:** 137/142 (96.5%), Cohen's kappa = **0.9232** (95% interval 0.84 to 0.98).
- **Type agreement:** 86/142 (60.6%), Cohen's kappa = **0.4991** (95% interval 0.35 to 0.62).
- **Difference between the two kappas** (outcome minus type), taken inside each resample: 95% interval 0.27 to 0.57, which leaves zero out.
- **Agreement on both:** 83/142 (58.5%), leaving **59 unresolved pairs** (47 Kimi, 12 Anthropic): 54 disagree on `type` only, 3 on `outcome` only, and 2 on both.

**What follows is plain:** on the same 12 critiques, the two readers record almost the same outcomes (`taken` 70.1% vs 71.6%, kappa 0.9232), so **outcomes can be compared across families** on the outcome-agreed base of Section 3.2 (within the exclusions and limits below). On `type`, they diverge sharply (kappa 0.4991; `security` 34.7% vs 14.2%, `test` 12.5% vs 36.5%), so **types cannot be compared across families**, because for Google and OpenAI the critic's family and the reader coincide.

### 3.5 Written Reasons for `not_taken`

Across the corpus, there are **26 `not_taken` findings** (counting each paired finding once, each single-reader row once, and each unpaired row once: 5 single-reader findings, 7 pairs agreed on both `outcome` and `type`, 11 pairs agreed on `not_taken` but differing on `type`, and 3 unpaired rows — 44 reader rows in section 5 of the counting output: 21 from the OpenAI-family reader and 23 from the Google-family reader). One agent (the lead of the squad that writes the assets) grouped all 44 rows one by one, with no script, into 4 categories; the two paired rows of every double-read finding fall in the same group:

| Reason group | Meaning / examples from `Changes from` | Findings | Share of findings | Reader rows (OpenAI-family / Google-family / Total) |
|---|---|---:|---:|---:|
| **Waits for a run or an owner outside the author's reach** | "needs the administrator's setup / fixtures", "waits for a person and a normal computer", "for the index owner (Open)", "their rules are not readable by the owner (Open)" | 17 | 65.4% | 15 / 17 / 32 |
| **Out of scope of this version** | New work the owner chose not to do now; a rule for the asset folder, not this asset; "this round only dates and re-proves"; "v6 changes only what the critique required" | 4 | 15.4% | 2 / 4 / 6 |
| **The author disagrees, with a reason** | The critic's claim was wrong (`kimi-agent-setup` v1 D3, D9); "not a required correction, and not established as a fact" (`codex-agent-setup` v5); renumbering would break citations (the market-agent asset, v1 C5) | 4 | 15.4% | 3 / 2 / 5 |
| **Already fixed** | the core-team asset, v4 C1: "already fixed in v4, as the critique says" | 1 | 3.8% | 1 / 0 / 1 |
| **Total** | | **26** | **100.0%** | **21 / 23 / 44** |

Most `not_taken` findings (**17 of 26**, 65.4%) are re-measurements waiting for a run, fixture, or owner outside the author's reach. All 17 of those findings come from the 6 Kimi critiques written on a single day (`2026-11-20`), which account for 21 of the 26 `not_taken` findings overall (80.8%). Only **4 of 26** findings (15.4%) reflect an explicit disagreement by the author.

## 4. Limits

1. **"Taken" does not mean "right."** `taken` means the author accepted the change, not that the finding was right. An author who fixes to avoid arguing makes a weak finding `taken`, while one who declines makes a right finding `not_taken`.
2. **Few authors, mostly one.** Most `Changes from` sections were written by 1 agent (that squad's lead), so outcomes also describe that author's editing choices.
3. **Family is not separable from task, asset, and date.** All 4 Anthropic critiques are on 1 asset (`agent-launcher`); 6 of the 8 Kimi critiques were written on 1 day (`2026-11-20`) and asked mainly for re-measurements; 7 of the 11 OpenAI critiques are on 2 assets (`codex-agent-setup` and `antigravity-agent-setup`) in the early period (`2026-10-30` to `2026-11-01`). The record of which tasks cite a critique covers 10 of the 33 critiques, and does not say which task requested it. This case does not attribute differences to model family.
4. **One reader for Google and OpenAI.** Google critiques have only the OpenAI-family reader and OpenAI critiques have only the Google-family reader, so family and reader coincide; the 12 common critiques measure the reader effect.
5. **Type order and merged `fact`.** The type order decides double cases: `security` comes first and grows by rule, not by family. `fact` joins "not true" and "not proven".
6. **Three `no_record` critiques.** Three critiques have no `Changes from` section: for 2 OpenAI critiques on 1 asset (`antigravity-agent-setup`, v8; 19 findings: 17 and 2), the next version says they were closed in v8 while v8 does not record them; 1 Google critique (v7) has no section (and 0 findings). This moves OpenAI's outcomes.
7. **"What to re-measure" disagreement.** The two readers chose differently whether the "What to re-measure" items of the 6 one-day Kimi critiques are findings and how to type them; many of the 47 Kimi unresolved pairs (35 of 47 are in those 6 critiques) and unpaired rows are there.
8. **One wrong pair.** A repeated label (`3`) in 1 critique (the market-agent asset, v1) paired two different findings under file-order matching. It does not change the 221 counted findings, but pairing by label and text block gives type agreement 85/142, type kappa 0.4913, and outcome kappa 0.9239 (instead of 86/142, 0.4991, and 0.9232). This case keeps the counting program's numbers and states this.
9. **Two minor defects in the counting program.** Code review found 2 minor defects in the counting program (untrimmed spaces in two output sections, and overwriting the active-reader count on families that mix one- and two-reader critiques) with no effect on these data, because no family here mixes one- and two-reader critiques.
10. **Reader runtime and reasoning settings.** The OpenAI-family reader ran with minimal reasoning settings and read 22 critiques in 3 minutes; the Google-family reader read 23 critiques in 11 minutes. The numbers do not measure whether this changed the readings.
11. **Changing rules and overlapping roles.** Critiques were written at different dates, on different asset versions, and under different house rules (the rule for public texts came later). Both readers also wrote other critiques in the material, and 4 critiques are by the recounter; the recount is mechanical.
12. **The reasons were grouped by one agent, with no script.** The 4 groups of Section 3.5 are the squad lead's reading of the written reasons; the recount redid the table, not the grouping.
13. **No person checked a sample of the readings.** The readers and the recounter are AI models.
14. **The intervals rest on 12 critiques.** They were added after v1.0: the 12 critiques are resampled 10,000 times, each with all its pairs, and the interval runs between the 2.5th and the 97.5th percentile. Twelve groups are few, so the intervals are rough and tend to come out too narrow. They describe which critiques were drawn, not the readers' errors, and they are on the counting program's kappas (0.9232 and 0.4991), not on those of limit 8. The recounter redid them with its own program and found the same limits; run again with two other seeds, no limit of the series moved by more than 0.10, and no percentage by more than one point.

## 5. Data

One table, with no file names, no labels and no quotes, and a script that recounts Section 3.4 from it ([`recount.py`](data/part-3/recount.py),
standard library only):

- [`units.tsv`](data/part-3/units.tsv): the 150 units on the 12 critiques read by both readers, that is 142 pairs and 8 unpaired rows, with
  each reader's outcome and type, the critic's family, and how the pair was made.

The script gives each reader's rows, the pairing, the agreement, the two kappas and their intervals. The pairing needs
the critiques'
text and is not redone: the table holds its result, with the one wrong pair of limit 8. The per-family counts of
Sections 3.1 to 3.3, which also rest on the 21 critiques read by one reader, and the reasons of Section 3.5 are not in
the table. The critiques, the readers' quotes and the assets stay private.

## 6. Next

Part 2 of the series counts what one reviewer flagged, inside one vendor; part 1 asks what changed in the record when
that reviewer came in. Questions on this case: [open an issue in this repository](https://github.com/zerdastudio/ai-agent-review-case-studies/issues).
