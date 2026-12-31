# FuzzyCaml benchmark

This benchmark measures how many real compiler bugs [FuzzyCaml](https://github.com/echoumcp1/fuzzycaml) finds and how quickly. 

## The bugs

This benchmark consists of real bugs that were fixed in OxCaml and OCaml. `oxcaml/` has 104 bugs to put back into OxCaml, and `ocaml/` has 57 bugs to put back into OCaml. The ID of a bug names the PR that fixed it, or the commit if there is no PR.

In each folder, `bugs.json` has a short summary of the fix, the fix PR, the bug, and the flags of each bug. `patches/<ID>.diff` backports the bug, and `reproducers/<ID>.ml` reproduces it. FuzzyCaml runs against one compiler per group, which has all the bugs of that group.

Many bugs have a switch, so that they need only one build together. Their patch keeps the fixed code and adds the old code behind `Misc.bug "<ID>"`. `patches/switches.patch` adds this function, which reads the environment variable `BENCH_BUGS`. A bug that changes a type, an interface or the runtime has a build of its own.

OxCaml has four groups:

| group | bugs | |
|---|---|---|
| `newer` | 26 | added later, 15 from OxCaml and 11 from OCaml |
| `older` | 68 | the first bugs of this benchmark, 63 from OxCaml and 5 from OCaml |
| `frequent` | 5 | FuzzyCaml finds them within seconds |
| `match-in-match` | 5 | bugs of `-flambda2-match-in-match` |

OCaml has three groups:

| group | bugs | |
|---|---|---|
| `newer` | 38 | fixed in 2021 or later |
| `older` | 16 | fixed before 2021 |
| `frequent` | 3 | FuzzyCaml finds them within seconds |

The control compiler has none of the bugs. `patches/fixes.patch` also fixes bugs that were still open as of the commit in `settings.py`.

## Setup

Python 3 with SciPy 1.15 or newer, autoconf, and OCaml 5.4 with dune and menhir 20231231 in `PATH` is required. We have checked this benchmark on macOS with arm64 and on Linux with amd64. On amd64, `oxcaml/3960`, `oxcaml/6311`, `oxcaml/6388` and `oxcaml/7765` do not show; the last three are bugs in the arm64 backend.

```
python3 compilers.py setup   # downloads OxCaml, builds and installs it in work/
python3 compilers.py build   # one compiler for all bugs with a switch, one for each other bug and each group
python3 check.py             # each bug must show in its reproducer
```

Add `--compiler ocaml` to these commands for the OCaml bugs. They build OCaml twice, without and with flambda.

Set `FUZZYCAML_BENCH_WORK` to use another folder than `work/`.

## Measuring a version of FuzzyCaml

```
python3 bench.py run fuzzycaml.exe results/new.json --group newer
python3 bench.py compare --old results/old.json --new results/new.json
```

`run` does five runs with different seeds. `--runs N` does N of them and `--parallel N` does N in parallel. Each run fuzzes the compiler of the group with three workers, until each worker has used 1600 seconds of CPU time.

One run uses ~5 cores, so `--parallel` should be at most a fifth of the number of cores.

Add `--compiler ocaml` to `run` for a group of OCaml bugs. FuzzyCaml then tests the builds without and with flambda in the same run.

`--mode props` runs FuzzyCaml with `--props`, which also compares with an upstream OCaml. Give the `bin` folder of an OCaml installation with `--plain-ocaml`.

`compare` uses the Mann-Whitney U test to check whether changes in metrics, such as number of different bugs found per run, are statistically significant. For new fuzzer features, we use p < 0.05 to determine if the feature(s) caused an increase in fuzzer performance. Each run counts as one sample.

## Tools

`tools/coverage.py` measures the expression, decision and condition coverage of generated programs, and how many of their parameters are used. A decision such as `a && b` is covered if it is both true and false while the program runs, and so are its conditions `a` and `b`.

To make a failing program smaller, try FuzzyCaml's `--shrink` first, then [Chamelon](https://github.com/oxcaml/oxcaml/tree/main/chamelon) for compiler crashes, or [Shrink Ray](https://github.com/DRMacIver/shrinkray) for any failure that a script can check.
