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
from fuzzing import fuzz
from settings import CONTROL, TARGETS, add_target_option
from switches import make_opam, make_switches


def checksum(*paths):
    files = [file for path in paths for file in (sorted(path.iterdir()) if path.is_dir() else [path])]
    return hashlib.sha256(b"".join(file.read_bytes() for file in files)).hexdigest()[:12]


def run(arguments):
    fuzzer, target = arguments.fuzzer.resolve(), TARGETS[arguments.compiler]
    if arguments.group not in target.groups:
        raise SystemExit(f"{target.name} has the groups {', '.join(target.groups)}")
    bugs = target.bugs_in(arguments.group)
    buggified = [bug for bug in bugs if bug in target.buggified]
    target.require_compilers([CONTROL, arguments.group, *bugs])
    mode = arguments.mode or ("ox" if target.name == "oxcaml" else "ocaml")
    if (mode == "ocaml") != (target.name == "ocaml"):
        raise SystemExit(f"--mode {mode} does not test {target.name}")
    logs = arguments.out.resolve().with_suffix("")
    logs.mkdir(parents=True)
    if mode == "props" and not arguments.plain_ocaml:
        raise SystemExit("--mode props compares with an upstream OCaml: give its bin folder with --plain-ocaml")
    # Each result has its own switches, so that two versions can run at the same time.
    folders = {name: logs / "switches" / name for name in (CONTROL, arguments.group, *bugs)}
    made = {name: make_switches(folder, target, name) for name, folder in folders.items()}
    fuzzed = {switch.name: switch / "bin" for switch in made[arguments.group]}
    if mode == "props":
        fuzzed["plain"] = arguments.plain_ocaml.expanduser().resolve()
    make_opam(logs / "opam", fuzzed)
    settings = dict(target=target.name, group=arguments.group, mode=mode, cpu_seconds=arguments.cpu_seconds, workers=arguments.workers,
                    parallel=arguments.parallel, compiler=checksum(*(build.compilers / arguments.group for build in target.builds)), fuzzer=checksum(fuzzer))
    starts, explained, lock = [], collections.defaultdict(set), threading.Lock()

    def one_run(seed):
        new = fuzz(fuzzer, mode, logs / "opam", fuzzed, seed, logs, arguments.workers, arguments.cpu_seconds)
        failed = [start for start in new if start["seconds"] is not None]
        with ThreadPoolExecutor(5) as pool:
            for start in failed:
                scripts = list((logs / start["folder"]).glob("failure*.sh"))
                script = scripts[0].read_text(encoding="latin-1") if scripts else ""
                start["bugs"] = blame(script, folders, arguments.group, bugs, buggified, explained, pool) if script else []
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
        # Older results have neither: bench.py did one run at a time, and tested only OxCaml.
        result["settings"].setdefault("parallel", 1)
        result["settings"].setdefault("target", "oxcaml")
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
        # A failure that is blamed on several bugs counts once.
        known = sum(bool(start["bugs"]) for start in failed)
        runs.append(dict(first=first, known=known, bytes=[start["bytes"] for start in failed if start["bytes"]], programs=sum(start["programs"] for start in starts)))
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
    print(f"{len(runs)} runs of {settings['cpu_seconds']} CPU seconds per worker, {settings['target']} group {settings['group']}: "
          f"{statistics.mean(len(run['first']) for run in runs):.1f} different bugs per run")
    for bug in TARGETS[settings["target"]].bugs_in(settings["group"]):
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
    # The README says which measure decides, and what the second one shows.
    measures = {
        "different bugs per run": lambda run: len(run["first"]),
        "failures with a known bug": lambda run: run["known"],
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
    command.add_argument("--group", choices=list(dict.fromkeys(group for target in TARGETS.values() for group in target.groups)), required=True)
    add_target_option(command)
    seeds = command.add_mutually_exclusive_group()
    seeds.add_argument("--runs", type=int, default=5, help="how many runs, with the seeds 1, 2, 3 ... (default: 5)")
    seeds.add_argument("--seeds", type=int, nargs="+", help="run these seeds, for example to add runs to an earlier result")
    command.add_argument("--mode", choices=["ox", "ocaml", "props"], help="default: ox for OxCaml, ocaml for OCaml")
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
