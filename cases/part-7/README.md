# Part 7: the old cases on the versions that came after, and the cases of thirty new reviews

## The old cases

[`run_cases.py`](run_cases.py) runs the 398 cases of [part 6](../part-6/), unchanged, on
2.0.4, 2.0.5 or 2.0.6 of zerda-vector-memory, and compares each exit with
[`data/part-7/cases.tsv`](../../data/part-7/cases.tsv).

```
python3 -m venv venv
venv/bin/python -m pip install numpy==2.5.5
venv/bin/python -m pip install --no-deps --target lib-2.0.6 zerda-vector-memory==2.0.6
venv/bin/python <this folder>/run_cases.py lib-2.0.6 2.0.6
```

It takes about a minute, needs no network and must not run as `root` (the README of part 6 says why).

`adapted/` holds the two cases that end with an error of their own on 2.0.5 and 2.0.6: they read the last line of an
error message that the fixed command no longer prints. In each of them one expression changed, from `[-1]` to `[-1:]`,
so that an empty message is no error; what they check is as it was. The script runs them too: they exit 1 on 2.0.4 and
0 on the other two.

## The new cases

`new/` holds the 217 cases that thirty new reviews left: `a01` to `a15` read 2.0.4, `b01` to `b15` read 2.0.6. Only
the names of the files were changed, from `caso_` to `case_`. A 218th, `case_04` of `b05`, is not here: it read the
version number, which we had hidden from the reviews, and accused the library of our own mask.

```
venv/bin/python <this folder>/run_new_cases.py lib-2.0.6 2.0.6
```

It takes 2.0.4 too, and compares each exit with [`data/part-7/new_cases.tsv`](../../data/part-7/new_cases.tsv), which
also says to which defect each case belongs. It takes about a minute. One case depends on timing and is tried up to
twenty times; `examples/pairs.toml` is the file of the library that two cases read.

## The versions

| version | fingerprint of the library's files, as in the README of part 6 |
|---|---|
| 2.0.4 | `199823dadc1248dc2acad93b290e3b597e74a04be064ace297c836fbecada158` |
| 2.0.5 | `9fbb450816fb1c1c65e3a1c8d261a2246be4bde29cd6b73ba79d12c98cc6b564` |
| 2.0.6, tag `v2.0.6`, commit `3c704df9bb9a` | `fb3aa507406dcd2ffbcae479bc3a5ce6301ca3dd33e187e0113ef40955777979` |

The 205 cases of part 5 on the later versions of zerda-llm-router run with the script of [part 5](../part-5/). Their
exits on five versions are in [`data/part-7/router_cases.tsv`](../../data/part-7/router_cases.tsv). From 2.1.2 on that
script says "not as expected: 22" and exits 1: it compares with 2.1.1, and those are the 22 cases cured since.
