# Part 6: the 398 cases of the first and second reviews

These are the cases behind [part 6](../../part-6-a-second-ai-review.md), as the reviewers wrote them, one folder
per launch: `01-first` is the first review of pair 1, `01-claude` and `01-codex` are its two second readers, and
`-again` is the one new launch of a Codex that its provider's filter had stopped. Two stopped launches (`05-codex` and
`14-codex`) left no case, and have no folder. Only the names of the files were changed: they began with another word.
Which defect each case shows is in [`data/part-6/cases.tsv`](../../data/part-6/cases.tsv), and what the two judges and
the three later readings said of each defect is in the tables next to it. **A case that exits 1 shows a behaviour, not
yet a defect:** that is what the judges were asked.

## Run them

The library needs numpy, and so does the Python that runs the script. On a Unix system, from an empty folder:

```
python3 -m venv venv
venv/bin/python -m pip install numpy==2.5.5
venv/bin/python -m pip install --no-deps --target lib-2.0.4 zerda-vector-memory==2.0.4
venv/bin/python <this folder>/run_cases.py lib-2.0.4
```

All 398 exit 1 on 2.0.4, and the script exits 0 because that is what the table expects. A clone of the library's
repository, at the tag `v2.0.4`, does as well as the folder made by pip. No case needs the network. It takes about a
minute. Do not run it as `root`: two cases (`03-first/case_04_recall_read_only_file.py` and
`13-first/case_06_recall_needs_to_write.py`) need a file that cannot be written, and `root` can write it.

For the version that came after:

```
venv/bin/python -m pip install --no-deps --target lib-2.0.5 zerda-vector-memory==2.0.5
venv/bin/python <this folder>/run_cases.py lib-2.0.5 2.0.5
```

There 249 exit 0 and 147 exit 1. Two are shown as `error` (`11-claude/case_08_cli_output_error_exit_1.py` and
`13-claude/case_03_cli_output_error_exits_1.py`): they read the last line of an error message that the cured command
no longer prints. The cases that still exit 1 belong to defects that no judge accepted, or that 2.0.5
left as they were or cured only with words or with a warning: `in_2_0_5`, in
[`data/part-6/readings.tsv`](../../data/part-6/readings.tsv), says which.

## Fingerprints

SHA-256 of the list of the library's files, from inside the folder `vector_memory` that pip leaves:

```
find . -name '*.py' | LC_ALL=C sort | xargs sha256sum | sha256sum
```

| version | fingerprint |
|---|---|
| 2.0.4, tag `v2.0.4`, commit `afe4885afce6`: the code the reviewers read | `199823dadc1248dc2acad93b290e3b597e74a04be064ace297c836fbecada158` |
| 2.0.5, tag `v2.0.5`, commit `10d9fc7a379f` | `9fbb450816fb1c1c65e3a1c8d261a2246be4bde29cd6b73ba79d12c98cc6b564` |

`SHA256SUMS` lists the files of this folder (`sha256sum -c SHA256SUMS`).
