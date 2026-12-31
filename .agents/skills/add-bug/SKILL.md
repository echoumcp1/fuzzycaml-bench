---
name: add-bug
description: Add a fixed OxCaml or OCaml bug to fuzzycaml-bench - choose it, undo the fix with `Misc.buggify` or a patch of its own, write the reproducer, look for the same bug in the other folder, and check that it does not hide the other bugs of its group. Use when asked to add, port or replace bugs in the benchmark.
---

# Add a bug to the benchmark

`oxcaml/` and `ocaml/` have the same layout: an entry in `bugs.json`, `patches/<ID>.diff` and `reproducers/<ID>.ml`. The ID is `<project>/<PR of the fix>`, or `<project>/<commit>` if there is no PR. The project is the repository of the fix.

## 1. Choose the bug

- Choose bugs by area and age. Do not choose them by what FuzzyCaml can generate, because then the benchmark only confirms what it does well.
- The bug must be a crash, a compiler error on a valid program, or a wrong output. A slow compile or a missed optimization does not count.
- The code of the fix must still exist in the compiler at the commit in `settings.py`, and the fix must be in it. Drop the bug if the code was rewritten, or if it needs a change in `stdlib/`, another architecture or another assembler. Write down the reason.
- Look for a twin. OxCaml often takes fixes from OCaml under another PR number. Search the title, the function names and the text of the PR in both folders. Then run the reproducer on the other project's compiler with the similar bug. If it is the same bug, keep only the one in `ocaml/`. The same number in both projects does not mean the same bug.

## 2. Put it back

Bring back the original fault in the code where it lives today, with the smallest change that does it. Read the diff of the fix first. If `patch -R` succeeds with an offset or fuzz, read the result, because a hunk can land in the wrong function.

**With `Misc.buggify`, if possible.** Keep the fixed code and put the old code behind the name of the bug:

```ocaml
| Uvar _ | Uconst _ when Misc.buggify "ocaml/983" -> true
```

All buggified bugs share one build, so a new one costs almost nothing. `settings.py` finds these bugs by searching the patches for `buggify "<ID>"`.

**With a build of its own**, if the bug changes a type, an interface, the runtime or a file that cannot use `Misc`. The patch then replaces the fixed code. `BUGGIFY` is set only for the compiler, not for the generated programs, so a bug in the runtime always needs its own build.

## 3. Write the reproducer

Start from the test of the fix. The program must be small, end within a few seconds, print its result, and give the right answer with the control compiler.

- `(* FLAGS -O3 -flambda2-match-in-match *)` adds a set of flags. `check.py` tries it first, and then its own `FLAG_SETS`.
- `(* FLAGS BYTECODE -g *)` uses `ocamlc`.
- `(* FILE name.ml flags *)` starts a new file, also for C stubs.

## 4. Check it

```
python3 compilers.py build <ID>
python3 check.py <ID>
```

Add `--compiler ocaml` for a bug in `ocaml/`. `check.py` says that a bug shows if the program behaves differently with the control compiler. Read both outputs too: the difference must be the symptom from the issue, and not other damage from the patch.

## 5. Add it to a group

Add the entry to `bugs.json`. Copy the title from GitHub, and set `newer` or `older` by the date of the fix. The README has the dates and the number of bugs in each group. Then:

1. Build the group. Its patches must apply together, so two bugs cannot change the same lines.
2. Do a short fuzzing run of the group with `bench.py run ... --runs 1`. If one bug causes most of the failures, it hides the others: move it to `frequent`.
3. Look at the failures without a known bug. Each one is a new compiler bug, two bugs that only fail together, or a failure that `blame.py` cannot repeat.
4. Run `check.py` for the whole folder, and update the numbers in the README.
