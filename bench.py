"""Measures how many bugs FuzzyCaml finds.

  bench.py run FUZZER OUT.json --group newer --runs 16 --parallel 4 --mode props --plain-ocaml ~/.opam/5.5.1/bin
  bench.py report RESULT.json...
  bench.py compare --old RESULT.json... --new RESULT.json...

FUZZER is a built fuzzycaml.exe. Each run has its own seed. A comparison needs at least five runs for each version.
"""
import argparse
import collections
import hashlib
import json
import statistics
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scipy.stats import PermutationMethod, mannwhitneyu

from blame import blame, program_size
from fuzzing import fuzz, make_switch
from settings import COMPILERS, CONTROL, GROUPS, bugs_in, require_compilers


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def run(arguments):
    fuzzer, bugs = arguments.fuzzer.resolve(), bugs_in(arguments.group)
    require_compilers([CONTROL, arguments.group, *bugs])
    logs = arguments.out.resolve().with_suffix("")
    logs.mkdir(parents=True)
    if arguments.mode == "props" and not arguments.plain_ocaml:
        raise SystemExit("--mode props compares with an upstream OCaml: give its bin folder with --plain-ocaml")
    # Each result has its own switch, so that two versions can run at the same time.
    switch = logs / "switch"
    plain_ocaml = arguments.mode == "props" and arguments.plain_ocaml.expanduser().resolve()
    switches = make_switch(switch, arguments.group, plain_ocaml)
    settings = dict(group=arguments.group, mode=arguments.mode, cpu_seconds=arguments.cpu_seconds, workers=arguments.workers,
                    parallel=arguments.parallel, compiler=checksum(COMPILERS / arguments.group), fuzzer=checksum(fuzzer))
    starts, explained, lock = [], collections.defaultdict(set), threading.Lock()

    def one_run(seed):
        new = fuzz(fuzzer, arguments.mode, switch, switches, seed, logs, arguments.workers, arguments.cpu_seconds)
        failed = [start for start in new if start["seconds"] is not None]
        with ThreadPoolExecutor(5) as pool:
            for start in failed:
                scripts = list((logs / start["folder"]).glob("failure*.sh"))
                script = scripts[0].read_text(encoding="latin-1") if scripts else ""
                start["bugs"] = blame(script, switch, arguments.group, bugs, explained, pool) if script else []
                start["bytes"] = program_size(script) if script else None
        with lock:
            starts.extend(new)
            arguments.out.write_text(json.dumps(dict(settings=settings, starts=starts), indent=1) + "\n")
        found = {bug for start in failed for bug in start["bugs"]}
        print(f"seed {seed}: {len(failed)} failures, {len(found)} different bugs, "
              f"{sum(not start['bugs'] for start in failed)} failures without a known bug", flush=True)

    with ThreadPoolExecutor(arguments.parallel) as pool:
        list(pool.map(one_run, arguments.seeds or range(1, arguments.runs + 1)))


def load(paths):
    """(settings, one entry for each seed)."""
    results = [json.loads(path.read_text()) for path in paths]
    for result in results:
        # Older results have no "parallel", because bench.py did one run at a time.
        result["settings"].setdefault("parallel", 1)
    settings = results[0]["settings"]
    if any(result["settings"] != settings for result in results):
        raise SystemExit("these results come from different settings, compilers or fuzzers")
    by_seed = collections.defaultdict(list)
    for result in results:
        repeated = by_seed.keys() & {start["seed"] for start in result["starts"]}
        if repeated:
            raise SystemExit(f"seed {min(repeated)} is in two results")
        for start in result["starts"]:
            by_seed[start["seed"]].append(start)
    runs = []
    for starts in by_seed.values():
        failed = sorted((start for start in starts if start["seconds"] is not None), key=lambda start: start["seconds"])
        first = {}
        for start in failed:
            for bug in start["bugs"]:
                first.setdefault(bug, start["seconds"])
        runs.append(dict(first=first, bytes=[start["bytes"] for start in failed if start["bytes"]], programs=sum(start["programs"] for start in starts)))
    return settings, runs


def mann_whitney(before, after):
    """(p-value, chance that a run of [after] has the larger value)."""
    # The default method is wrong here: runs find a small number of bugs, so many of them tie.
    result = mannwhitneyu(after, before, method=PermutationMethod(n_resamples=100_000, rng=0))
    return result.pvalue, result.statistic / (len(before) * len(after))


def share(runs, bug):
    return f"{sum(bug in run['first'] for run in runs)}/{len(runs)}"


def report(arguments):
    settings, runs = load(arguments.results)
    print(f"{len(runs)} runs of {settings['cpu_seconds']} CPU seconds per worker, group {settings['group']}: "
          f"{statistics.mean(len(run['first']) for run in runs):.1f} different bugs per run")
    for bug in bugs_in(settings["group"]):
        times = [run["first"][bug] for run in runs if bug in run["first"]]
        print(f"{bug:>20}  " + (f"found in {share(runs, bug)} runs, first after {statistics.median(times):.0f} CPU s" if times else "not found"))


def compare(arguments):
    (old_settings, old), (new_settings, new) = load(arguments.old), load(arguments.new)
    if {**old_settings, "fuzzer": None} != {**new_settings, "fuzzer": None}:
        raise SystemExit("the two versions ran with different settings or compilers")
    if min(len(old), len(new)) < 2:
        raise SystemExit("a comparison needs at least two runs of each version, and five to show anything")
    found = sorted({bug for run in old + new for bug in run["first"]})
    if not found:
        raise SystemExit("no run found a bug")
    measures = {
        "different bugs per run": lambda run: len(run["first"]),
        "programs per run": lambda run: run["programs"],
        "mean CPU seconds to a bug": lambda run: statistics.mean(run["first"].get(bug, old_settings["cpu_seconds"]) for bug in found),
        "median kB of a failing program": lambda run: statistics.median(run["bytes"]) / 1000 if run["bytes"] else None,
    }
    for name, measure in measures.items():
        before, after = ([value for value in map(measure, runs) if value is not None] for runs in (old, new))
        chance, larger = mann_whitney(before, after)
        print(f"{name:32}{statistics.mean(before):9.1f} -> {statistics.mean(after):8.1f}   p = {chance:.3f}, larger in {larger:.0%}")
    print("runs that found each bug:")
    for bug in found:
        print(f"{bug:>20}  {share(old, bug)} -> {share(new, bug)}")
    if min(len(old), len(new)) < 5:
        print("Fewer than five runs for a version: this comparison shows nothing yet.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("run")
    command.add_argument("fuzzer", type=Path)
    command.add_argument("out", type=Path)
    command.add_argument("--group", choices=GROUPS, required=True)
    seeds = command.add_mutually_exclusive_group()
    seeds.add_argument("--runs", type=int, default=5, help="how many runs, with the seeds 1, 2, 3 ... (default: 5)")
    seeds.add_argument("--seeds", type=int, nargs="+", help="run these seeds, for example to add runs to an earlier result")
    command.add_argument("--mode", choices=["ox", "props"], default="ox")
    command.add_argument("--plain-ocaml", type=Path, metavar="BIN", help="the bin folder of an upstream OCaml, for --mode props")
    command.add_argument("--cpu-seconds", type=int, default=1600, help="CPU time of each worker (default: 1600)")
    command.add_argument("--workers", type=int, default=3, help="fuzzers in each run (default: 3)")
    command.add_argument("--parallel", type=int, default=1, help="how many runs at the same time (default: 1)")
    command.set_defaults(action=run)
    command = commands.add_parser("report")
    command.add_argument("results", type=Path, nargs="+")
    command.set_defaults(action=report)
    command = commands.add_parser("compare")
    command.add_argument("--old", type=Path, nargs="+", required=True)
    command.add_argument("--new", type=Path, nargs="+", required=True)
    command.set_defaults(action=compare)
    arguments = parser.parse_args()
    arguments.action(arguments)
