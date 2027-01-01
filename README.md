# FuzzyCaml benchmark

This benchmark measures how many real compiler bugs [FuzzyCaml](https://github.com/echoumcp1/fuzzycaml) finds and how quickly. 

## The bugs

This benchmark consists of real bugs that were fixed in OxCaml and OCaml. `oxcaml/` has 127 bugs to put back into OxCaml, and `ocaml/` has 87 bugs to put back into OCaml. No bug is in both folders. The ID of a bug names the PR that fixed it, or the commit if there is no PR.

In each folder, `bugs.json` has a short summary of the fix, the fix PR, the bug, and the flags of each bug. `patches/<ID>.diff` backports the bug, and `reproducers/<ID>.ml` reproduces it. FuzzyCaml runs against one compiler per group, which has all the bugs of that group.

Many bugs are buggified, so that they need only one build together. Their patch keeps the fixed code and adds the old code behind `Misc.buggify "<ID>"`, like `BUGGIFY` in FoundationDB. `patches/buggify.patch` adds this function. The environment variable `BUGGIFY` has the IDs of the enabled bugs. A bug that changes a type, an interface or the runtime has a build of its own.

The toplevel `ocaml` of each compiler has the same bugs as its `ocamlc`, and a bug in the runtime is also in the `ocamlrun` that runs the toplevel. A compiler without the bugs compiles the toplevel, so a bug can miscompile the program that is tested, but not the toplevel itself.

OxCaml has four groups:

| group | bugs | |
|---|---|---|
| `newer` | 55 | fixed in October 2026 or later |
| `older` | 59 | fixed before October 2026 |
| `frequent` | 8 | FuzzyCaml finds them within seconds |
| `match-in-match` | 5 | bugs of `-flambda2-match-in-match` |

OCaml has three groups:

| group | bugs | |
|---|---|---|
| `newer` | 37 | fixed in 2024 or later |
| `older` | 44 | fixed before 2024 |
| `frequent` | 6 | FuzzyCaml finds them within seconds |

The control compiler has none of the bugs. `patches/fixes.patch` also fixes bugs that were still open as of the commit in `settings.py`.

## Setup

Python 3 with SciPy 1.15 or newer, autoconf, and OCaml 5.4 with dune and menhir 20231231 in `PATH` is required. We have checked this benchmark on macOS with arm64 and on Linux with amd64. On amd64, `oxcaml/6311`, `oxcaml/6388` and `oxcaml/7765` do not show, because they are bugs in the arm64 backend. On arm64, `oxcaml/2758`, `oxcaml/6424`, `oxcaml/7059`, `oxcaml/8000`, `oxcaml/8009`, `oxcaml/8019`, `oxcaml/8259`, `oxcaml/8262`, `oxcaml/8512`, `oxcaml/8515` and `oxcaml/8538` do not show. Most of them need the amd64 backend.

```
python3 compilers.py setup   # downloads OxCaml, builds and installs it in work/
python3 compilers.py build   # one compiler for all buggified bugs, one for each other bug and each group
python3 check.py             # each bug must show in its reproducer
```

Add `--compiler ocaml` to these commands for the OCaml bugs. They build OCaml twice, without and with flambda.

Set `FUZZYCAML_BENCH_WORK` to use another folder than `work/`.

## Measuring a version of FuzzyCaml

```
python3 bench.py run fuzzycaml.exe results/new.json --group newer
python3 bench.py compare --old results/old.json --new results/new.json
```

`run` does 48 runs with different seeds. `--runs N` does N of them and `--parallel N` does N in parallel. Each run fuzzes the compiler of the group with three workers, until each worker has used 1600 seconds of CPU time.

One run uses ~5 cores, so `--parallel` should be at most a fifth of the number of cores.

Add `--compiler ocaml` to `run` for a group of OCaml bugs. FuzzyCaml then tests the builds without and with flambda in the same run.

`--mode props` runs FuzzyCaml with `--props`, which also compares with an upstream OCaml. Give the `bin` folder of an OCaml installation with `--plain-ocaml`.

`compare` uses the Mann-Whitney U test to check whether changes in metrics, such as number of different bugs found per run, are statistically significant. For new fuzzer features, we use p < 0.05 to determine if the feature(s) caused an increase in fuzzer performance. Each run counts as one sample.

The first two rows measure how well a version finds bugs, and we always report both:

1. `different bugs per run` is the main measure, and it decides if a version finds more bugs. A bug counts once per run, however often the run finds it.
2. `failures with a known bug` is the number of failures per run that `blame.py` traced to at least one bug. A failure with several bugs counts once. It shows if a version finds the bugs more often. One frequent bug can cause most of these failures, so this row alone does not show that a version finds more bugs.

## Tools

`tools/coverage.py` measures the expression, decision and condition coverage of generated programs, and how many of their parameters are used. A decision such as `a && b` is covered if it is both true and false while the program runs, and so are its conditions `a` and `b`.

To make a failing program smaller, try FuzzyCaml's `--shrink` first, then [Chamelon](https://github.com/oxcaml/oxcaml/tree/main/chamelon) for compiler crashes, or [Shrink Ray](https://github.com/DRMacIver/shrinkray) for any failure that a script can check.
