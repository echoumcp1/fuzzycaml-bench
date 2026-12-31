"""coverage.py FUZZER COUNT: how much of COUNT generated programs runs.

- expression coverage: the expressions that run
- decision coverage: the decisions (conditions of if, while and when, and expressions with && or ||) that are both true and false
- condition coverage: the operands of &&, || and not in these decisions that are both true and false
- parameters whose value is used

Needs OCaml 5.4 or newer in PATH, best the newest one, because the programs run with it. FUZZYCAML_SWITCHES must name
only the switch of that OCaml. Each program comes from its own seed, since programs of one seed resemble each other."""
import os
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
# The first programs of a seed are small.
PROGRAMS_PER_SEED = 8


def run(folder, *command, **options):
    return subprocess.run([str(word) for word in command], cwd=folder, capture_output=True, text=True, errors="replace", **options)


class Coverage(NamedTuple):
    expressions: int
    expressions_run: int
    params: int
    params_used: int
    # For each decision and for each condition: the values that it had, some of "TF".
    decisions: list
    conditions: list


def coverage(counts):
    """Reads the file that count_coverage.ml describes."""
    first, *lines = counts.splitlines()
    decisions, conditions = [], []
    for line in lines:
        count, *evaluations = line.split()
        *operands, decision = [{values[i] for values in evaluations} - {"-"} for i in range(int(count) + 1)]
        decisions.append(decision)
        conditions += operands
    return Coverage(*map(int, first.split()), decisions, conditions)


def measure(fuzzer, counter, seed):
    """The Coverage of the program of this seed, or None if the program did not end normally."""
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, FUZZYCAML_SEED=str(seed), FUZZYCAML_DATABASE=f"{folder}/database")
        sample = run(folder, fuzzer, "--sample", PROGRAMS_PER_SEED, env=env).stdout
        programs = [program for program in sample.split("(* ---- *)\n") if program.strip()]
        if not programs:
            raise SystemExit("the fuzzer wrote no program")
        Path(folder, "program.ml").write_text(programs[-1])
        run(folder, counter, "program.ml", "counted.ml", check=True)
        try:
            compiled = run(folder, "ocamlc", "-w", "-a", "-I", "+unix", "unix.cma", "counted.ml", "-o", "counted", timeout=60)
            if compiled.returncode:
                return None
            run(folder, "ocamlrun", "./counted", timeout=20)
        except subprocess.TimeoutExpired:
            return None
        counts = Path(folder, "counts")
        return coverage(counts.read_text()) if counts.exists() else None


def describe(name, shares):
    if not shares:
        return print(f"{name}: no program is large enough")
    nearly_all = sum(share >= 0.95 for share in shares) / len(shares)
    print(f"{name}: mean {statistics.mean(shares):.0%}, at least 95% in {nearly_all:.0%} of {len(shares)} programs")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fuzzer, count = Path(sys.argv[1]).resolve(), int(sys.argv[2])
    with tempfile.TemporaryDirectory() as folder:
        counter = Path(folder, "count_coverage.exe")
        (Path(folder) / "count_coverage.ml").write_text((HERE / "count_coverage.ml").read_text())
        run(folder, "ocamlopt", "-I", "+compiler-libs", "ocamlcommon.cmxa", "count_coverage.ml", "-o", counter, check=True)
        with ThreadPoolExecutor(4) as pool:
            results = [result for result in pool.map(lambda seed: measure(fuzzer, counter, seed), range(1, count + 1)) if result]
    print(f"{len(results)} of {count} programs measured")
    # Shares of tiny programs say little.
    describe("expression coverage", [r.expressions_run / r.expressions for r in results if r.expressions >= 20])
    for name, lists in ("decision", [r.decisions for r in results]), ("condition", [r.conditions for r in results]):
        describe(f"{name} coverage", [sum(len(seen) == 2 for seen in values) / len(values) for values in lists if len(values) >= 5])
        ran = [seen for values in lists for seen in values if seen]
        print(f"  {sum(len(seen) == 1 for seen in ran)} of the {len(ran)} {name}s that run always have the same value")
    describe("parameters that are used", [r.params_used / r.params for r in results if r.params >= 5])
