# Part 5: the 205 cases of the eighteen runs

These are the cases behind the 37 defects of [part 5](../../part-5-eighteen-reviews-before-a-release.md), as the models
wrote them during the runs, one folder per run (`run-01` to `run-18`). Nothing in them was changed. Which defect each
one proves is in [`data/part-5/cases.tsv`](../../data/part-5/cases.tsv); two of them prove none (below).

## Run them

```
git clone https://github.com/zerdastudio/llm-router
cd llm-router && git checkout a2208eeee561
python3 <this folder>/run_cases.py .
```

The library has no dependencies, and no case needs the network. The script copies the clone's `src/` to a temporary
folder, runs every case next to it and compares each exit with the table. On the release 181 cases exit 0, their
defects are cured there, and 24 exit 1: the 22 of the 13 defects left open, and the two that were not confirmed. It
exits 0 when every exit is the expected one. On our machine, with Python 3.12 and 3.14, it takes less than a minute.

On version 2.1.2 (check out `48d86f557002`) it says `not as expected: 22` and exits 1: they are the 22 cases of the 13
defects, which exit 0 there because 2.1.2 cures them.

For the public 2.1.0, check out `31cc8a1` and add `v2.1.0` to the command. There 181 cases exit 1, 3 exit 0, and 21
give no verdict (20 end with a traceback, one runs out of time): they use what 2.1.1 added, or wait for something
2.1.0 never does.

## The two cases that were not confirmed

- `run-03/caso_01_cap_tolerance.py`: the cap takes a call that passes it by less than a billionth of the cap. It is a
  choice, and a test of the library asks for it.
- `run-08/caso_05_answer_does_not_end_failures.py`: it calls an "answer" a reply with no text, which the library
  counts as a failure everywhere else.

## The free model

`free_model/free_cap.py <clone>` sends 100 requests to a model declared free whose provider bills 0.05 dollars a call,
on a cap of 0.10: one after the other, then one followed by 99 sent together. In a row, on 2.1.0 and on the release it
stops after 2 or 3 requests; together, without prices all 100 go through, on every version. To see the hole the cures
had opened, put it back into a copy of the release and run the script again:

```
patch -p1 < <this folder>/free_model/reopen_the_hole.diff
python3 <this folder>/free_model/free_cap.py .
```

In a row too, it now sends all 100 requests, spends 5.00 dollars and exits 1. The patch takes one line out of the
release; it is not the code of that round, which is not public.

## Fingerprints

SHA-256 of the list of the library's files, from the top of a clone:

```
find src/llm_router -name '*.py' | LC_ALL=C sort | xargs sha256sum | sha256sum
```

| version | fingerprint |
|---|---|
| the code the runs read (not public) | `a4c0fd206574656bd7b430a984ea60775acb77738283c0faaac063a6a4fd988f` |
| 2.1.0, commit `31cc8a1` | `02f2aafeaad3732a0d6d4f4344cecd082c7e9e25a2c0690130ce41245d5da3d6` |
| the release, 2.1.1 | `f6213f123ed2395e80523928c6698f83e3e6bc7dc1ecee63edce8f591ffb4cbf` |
| 2.1.2, commit `48d86f557002` | `e0ed490631c1faa2f1cc68c4276efb66f3781f96a4b375b1357ee11e789ee3c8` |

`SHA256SUMS` lists the files of this folder (`sha256sum -c SHA256SUMS`). The fingerprint of what each run left, its
cases and its list of findings in one diff, is in [`runs.tsv`](../../data/part-5/runs.tsv).
