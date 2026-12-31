# FuzzyCaml benchmark

This benchmark measures how many real compiler bugs [FuzzyCaml](https://github.com/echoumcp1/fuzzycaml) finds and how quickly. 

## The bugs

This benchmark consists of 104 real bugs in OxCaml and OCaml.

`bugs.json` has a short summary of the fix, the fix PR, the bug, and the flags of each bug. `patches/<ID>.diff` backports the bug, and `reproducers/<ID>.ml` reproduces it. There are four groups. FuzzyCaml runs against one compiler per group, which has all the bugs of that group:

| group | bugs | |
|---|---|---|
| `newer` | 26 | added later, 15 from OxCaml and 11 from OCaml |
| `older` | 68 | the first bugs of this benchmark, 63 from OxCaml and 5 from OCaml |
| `frequent` | 5 | FuzzyCaml finds them within seconds |
| `match-in-match` | 5 | bugs of `-flambda2-match-in-match` |

The control compiler has none of them. `patches/fixes.patch` also fixes bugs that were still open as of commit `a0f4c610`.

## Setup

Python 3 with SciPy 1.15 or newer, autoconf, and OCaml 5.4 with dune and menhir 20231231 in `PATH` is required. We have only checked this benchmark on macOS with arm64.

```
python3 compilers.py setup   # downloads OxCaml, builds and installs it in work/
python3 compilers.py build   # one compiler for each bug and each group
python3 check.py             # each bug must show in its reproducer
```

Set `FUZZYCAML_BENCH_WORK` to use another folder than `work/`.

## Measuring a version of FuzzyCaml

```
python3 bench.py run fuzzycaml.exe results/new.json --group newer
python3 bench.py compare --old results/old.json --new results/new.json
```

`run` does five runs with different seeds. `--runs N` does N of them and `--parallel N` does N in parallel. Each run fuzzes the compiler of the group with three workers, until each worker has used 1600 seconds of CPU time.

One run uses ~5 cores, so `--parallel` should be at most a fifth of the number of cores.

`--mode props` runs FuzzyCaml with `--props`, which also compares with an upstream OCaml. Give the `bin` folder of an OCaml installation with `--plain-ocaml`.

`compare` uses the Mann-Whitney U test to check whether changes in metrics, such as number of different bugs found per run, are statistically significant. For new fuzzer features, we use p < 0.05 to determine if the feature(s) caused an increase in fuzzer performance. Each run counts as one sample.

## Tools

`tools/coverage.py` measures the expression, decision and condition coverage of generated programs, and how many of their parameters are used. A decision such as `a && b` is covered if it is both true and false while the program runs, and so are its conditions `a` and `b`.

To make a failing program smaller, try FuzzyCaml's `--shrink` first, then [Chamelon](https://github.com/oxcaml/oxcaml/tree/main/chamelon) for compiler crashes, or [Shrink Ray](https://github.com/DRMacIver/shrinkray) for any failure that a script can check.
