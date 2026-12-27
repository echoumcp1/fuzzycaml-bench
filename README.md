# FuzzyCaml benchmark

This benchmark measures how many real compiler bugs [FuzzyCaml](https://github.com/echoumcp1/fuzzycaml) finds, and how fast. It has 104 bugs that OxCaml or OCaml fixed in the past, and a patch for each one that puts it back into OxCaml `a0f4c610`.

If you write generators for FuzzyCaml, please don't read the list of bugs first. The benchmark can only predict how well a generator finds new bugs if nobody wrote it for these ones.

## The bugs

`bugs.json` has the title, the original change, the symptom and the flags of each bug. `patches/ID.diff` puts the bug back, and `tests/ID.ml` shows it. There are four groups. FuzzyCaml runs against one compiler per group, which has all the bugs of that group:

| group | bugs | |
|---|---|---|
| `newer` | 26 | added later, 15 from OxCaml and 11 from OCaml |
| `older` | 68 | the first bugs of this benchmark, 63 from OxCaml and 5 from OCaml |
| `frequent` | 5 | FuzzyCaml finds them within seconds |
| `match-in-match` | 5 | bugs of `-flambda2-match-in-match` |

The control compiler has none of them. It is not plain OxCaml: `fixes.patch` also fixes bugs that were still open in `a0f4c610`. One of those alone caused a quarter of all failures before we fixed it.

## Setup

You need Python 3 with SciPy, autoconf, and OCaml 5.4 with dune and menhir 20231231 in `PATH`. We have only checked this on macOS with arm64. The setup takes 13 GB of disk space while it builds and 10 GB afterwards. The compilers take another 5 GB.

```
python3 compilers.py setup   # downloads OxCaml, builds and installs it in work/
python3 compilers.py build   # one compiler for each bug and each group
python3 check.py             # each bug must show in its test
```

Set `FUZZYCAML_BENCH_WORK` to use another folder than `work/`.

## Measuring a version of FuzzyCaml

```
python3 bench.py run fuzzycaml.exe results/new.json --group newer
python3 bench.py compare --old results/old.json --new results/new.json
```

`run` does five runs with different seeds. Each one fuzzes the compiler of the group for 15 minutes with three workers, then compiles every failing program again with the compilers of the single bugs to see which one was behind it. Leave the machine alone in the meantime, because other work changes the results.

`compare` uses the Mann-Whitney U test with one value per run, since a single lucky run can change an average a lot.

## Tools

`tools/run_share.py` measures how much of the generated programs runs, and how many parameters are used.

To make a failing program smaller, try FuzzyCaml's own `--shrink` first, then [Chamelon](https://github.com/oxcaml/oxcaml/tree/main/chamelon) for compiler crashes, or [Shrink Ray](https://github.com/DRMacIver/shrinkray) for any failure that a script can check.

## License

The scripts have the license in `LICENSE`. The patches and most tests come from OxCaml and OCaml and keep the license of those projects.
