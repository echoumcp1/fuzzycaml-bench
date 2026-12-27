"""expr_coverage.py FUZZER COUNT: how much of the generated programs runs, and how many of their parameters are used.

Needs an OCaml 5.2 with ocamlfind in PATH. FUZZYCAML_SWITCHES must name plain OCaml switches only, because the programs
run with that OCaml. Each program comes from its own seed, since programs of one seed resemble each other."""
import os
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The first programs of a seed are small.
PROGRAMS_PER_SEED = 8


def run(folder, *command, **options):
    return subprocess.run([str(word) for word in command], cwd=folder, capture_output=True, text=True, errors="replace", **options)


def measure(fuzzer, counter, seed):
    """(expressions, expressions that ran, parameters, used parameters), or None if the program did not end normally."""
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, FUZZYCAML_SEED=str(seed), FUZZYCAML_DATABASE=f"{folder}/database")
        sample = run(folder, fuzzer, "--sample", PROGRAMS_PER_SEED, env=env).stdout
        programs = [program for program in sample.split("(* ---- *)\n") if program.strip()]
        if not programs:
            raise SystemExit("the fuzzer wrote no program")
        Path(folder, "program.ml").write_text(programs[-1])
        run(folder, counter, "program.ml", "counted.ml", check=True)
        compiled = run(folder, "ocamlc", "-w", "-a", "-I", "+unix", "unix.cma", "counted.ml", "-o", "counted")
        if compiled.returncode:
            return None
        try:
            run(folder, "ocamlrun", "./counted", timeout=20)
        except subprocess.TimeoutExpired:
            return None
        return tuple(int(number) for number in Path(folder, "counts").read_text().split())


def describe(name, shares):
    nearly_all = sum(share >= 0.95 for share in shares) / len(shares)
    print(f"{name}: mean {statistics.mean(shares):.0%}, at least 95% in {nearly_all:.0%} of {len(shares)} programs")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    fuzzer, count = Path(sys.argv[1]).resolve(), int(sys.argv[2])
    with tempfile.TemporaryDirectory() as folder:
        counter = Path(folder, "count_exprs.exe")
        (Path(folder) / "count_exprs.ml").write_text((HERE / "count_exprs.ml").read_text())
        run(folder, "ocamlfind", "ocamlopt", "-package", "compiler-libs.common", "-linkpkg", "count_exprs.ml", "-o", counter, check=True)
        with ThreadPoolExecutor(4) as pool:
            results = [result for result in pool.map(lambda seed: measure(fuzzer, counter, seed), range(1, count + 1)) if result]
    # Shares of tiny programs say little.
    describe("expressions that run", [ran / total for total, ran, _, _ in results if total >= 20])
    describe("parameters that are used", [used / params for _, _, params, used in results if params >= 5])
