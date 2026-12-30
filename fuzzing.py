"""Runs FuzzyCaml against one compiler for a fixed CPU time, with several workers."""
import re
import shutil
import signal
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from cpu import cpu_seconds
from settings import COMPILERS, INSTALL, environment

FAILURES = ("backends disagree", "backend crashed", "property failed", "compiler crash: no backend compiled the program")
COUNTS = re.compile(r"ran (\d+) programs, compiled (\d+), (\d+) timed out, (\d+) rejected")
# After its first failure, a worker gets this long to write the report.
SECONDS_FOR_REPORT = 60


def write_script(path, text):
    path.write_text("#!/bin/sh\n" + text)
    path.chmod(0o755)


def make_switch(switch, compiler, plain_ocaml):
    """Makes the folder [switch]: an installation in which only ocamlopt is [compiler], and an `opam` that
    knows no other switch but [plain_ocaml], the bin folder of an upstream OCaml."""
    (switch / "bin").mkdir(parents=True)
    (switch / "opam").mkdir()
    (switch / "lib").symlink_to(INSTALL / "lib")
    for tool in (INSTALL / "bin").iterdir():
        if re.fullmatch(r"ocaml|ocamlc(\..*)?|ocamlopt(\..*)?", tool.name):
            real = COMPILERS / compiler if tool.name in ("ocamlopt", "ocamlopt.opt") else tool
            write_script(switch / "bin" / tool.name, f'OCAMLLIB="{INSTALL}/lib/ocaml" exec "{real}" "$@"\n')
        else:
            (switch / "bin" / tool.name).symlink_to(tool)
    switches = {"bugs": switch / "bin", **({"plain": plain_ocaml} if plain_ocaml else {})}
    write_script(switch / "opam/opam", "\n".join([
        'case "$1 $2 $3" in',
        f'  "switch list "*) printf "%s\\n" {" ".join(switches)} ;;',
        *(f'  "var --switch {name}") echo "{folder}" ;;' for name, folder in switches.items()),
        "  *) exit 1 ;;", "esac", ""]))
    return ",".join(switches)


def stop(process):
    for sign in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sign)
            process.wait(5)
        except (ProcessLookupError, PermissionError, subprocess.TimeoutExpired):
            pass


def fuzz_until_failure(fuzzer, mode, switch, switches, seed, folder, budget):
    """One start of the fuzzer, for at most [budget] seconds of CPU time. Returns the CPU time that it used, and whether
    it found a failure."""
    folder.mkdir()
    scratch = folder / "tmp"
    scratch.mkdir()
    env = environment(PATH=f"{switch}/opam:{os.environ['PATH']}", TMPDIR=scratch, FUZZYCAML_SEED=seed,
                      FUZZYCAML_SWITCHES=switches, FUZZYCAML_SAVE=folder)
    del env["OCAMLLIB"]
    process = subprocess.Popen([fuzzer, "--defer-shrink", f"--{mode}", "1000000"], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=env, text=True, errors="replace", start_new_session=True)
    lines, failed_at = [], []

    def read():
        for line in process.stdout:
            if not failed_at and line.strip() in FAILURES:
                failed_at.append(time.monotonic())
            lines.append(line)

    reader = threading.Thread(target=read)
    reader.start()
    used = 0
    while process.poll() is None:
        if failed_at:
            if time.monotonic() > failed_at[0] + SECONDS_FOR_REPORT:
                break
        else:
            used = cpu_seconds(process.pid) or used
            if used >= budget:
                break
        time.sleep(0.1)
    stop(process)
    reader.join(10)
    (folder / "log").write_text("".join(lines))
    shutil.rmtree(scratch, ignore_errors=True)
    return used, bool(failed_at)


def fuzz(fuzzer, mode, switch, switches, seed, folder, workers, budget):
    """One run. Each worker has [budget] seconds of CPU time, and starts the fuzzer again after a failure. Returns one
    entry for each start."""

    def work(worker):
        starts, used = [], 0
        while used < budget:
            place = folder / f"seed{seed}-worker{worker}-{len(starts)}"
            seconds, failed = fuzz_until_failure(fuzzer, mode, switch, switches,
                                                 seed * 100_000 + worker * 10_000 + len(starts), place, budget - used)
            # The last start can have less than a second left.
            if seconds < min(1, budget - used) and not failed:
                raise SystemExit(f"the fuzzer stopped at once, see {place}/log")
            # The next start must not repeat for nothing if a failure comes before the first measurement.
            used += max(seconds, 0.1)
            counts = COUNTS.findall((place / "log").read_text())
            starts.append(dict(seed=seed, folder=place.name, seconds=round(used, 1) if failed else None,
                               programs=int(counts[-1][0]) if counts else 0, rejected=int(counts[-1][3]) if counts else 0))
        return starts

    with ThreadPoolExecutor(workers) as pool:
        return [start for starts in pool.map(work, range(workers)) for start in starts]
