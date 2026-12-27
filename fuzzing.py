"""Runs FuzzyCaml against one compiler for a fixed time, with several workers."""
import re
import shutil
import signal
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from settings import COMPILERS, INSTALL, SWITCH, environment

FAILURES = ("backends disagree", "backend crashed")
COUNTS = re.compile(r"ran (\d+) programs, compiled (\d+), (\d+) timed out, (\d+) rejected")
# After its first failure, a worker gets this long to write the report.
SECONDS_FOR_REPORT = 60


def write_script(path, text):
    path.write_text("#!/bin/sh\n" + text)
    path.chmod(0o755)


def make_switch(compiler):
    """An installation in which only ocamlopt is [compiler], and an `opam` that knows no other switch."""
    shutil.rmtree(SWITCH, ignore_errors=True)
    (SWITCH / "bin").mkdir(parents=True)
    (SWITCH / "opam").mkdir()
    (SWITCH / "lib").symlink_to(INSTALL / "lib")
    for tool in (INSTALL / "bin").iterdir():
        if re.fullmatch(r"ocaml|ocamlc(\..*)?|ocamlopt(\..*)?", tool.name):
            real = COMPILERS / compiler if tool.name in ("ocamlopt", "ocamlopt.opt") else tool
            write_script(SWITCH / "bin" / tool.name, f'OCAMLLIB="{INSTALL}/lib/ocaml" exec "{real}" "$@"\n')
        else:
            (SWITCH / "bin" / tool.name).symlink_to(tool)
    write_script(SWITCH / "opam/opam", f"""case "$1 $2" in
  "switch list") echo bugs ;;
  "var --switch") echo "{SWITCH}/bin" ;;
  *) exit 1 ;;
esac
""")


def stop(process):
    for sign in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sign)
            process.wait(5)
        except (ProcessLookupError, PermissionError, subprocess.TimeoutExpired):
            pass


def fuzz_until_failure(fuzzer, seed, log, began, deadline):
    """One start of the fuzzer. Returns the seconds from [began] to its first failure, or None."""
    scratch, database = log.with_suffix(".tmp"), log.with_suffix(".db")
    scratch.mkdir()
    env = environment(PATH=f"{SWITCH}/opam:{os.environ['PATH']}", TMPDIR=scratch, FUZZYCAML_SEED=seed,
                      FUZZYCAML_SWITCHES="bugs", FUZZYCAML_DATABASE=database)
    del env["OCAMLLIB"]
    process = subprocess.Popen([fuzzer, "--defer-shrink", "--ox", "1000000"], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=env, text=True, errors="replace", start_new_session=True)
    lines, failed_at = [], []

    def read():
        for line in process.stdout:
            if not failed_at and line.strip() in FAILURES:
                failed_at.append(time.monotonic())
            lines.append(line)

    reader = threading.Thread(target=read)
    reader.start()
    while process.poll() is None:
        if time.monotonic() > (failed_at[0] + SECONDS_FOR_REPORT if failed_at else deadline):
            break
        time.sleep(0.1)
    stop(process)
    reader.join(10)
    log.write_text("".join(lines))
    shutil.rmtree(scratch, ignore_errors=True)
    shutil.rmtree(database, ignore_errors=True)
    return round(failed_at[0] - began, 1) if failed_at else None


def fuzz(fuzzer, seed, folder, workers, seconds):
    """One run. Each worker starts the fuzzer again after a failure. Returns one entry for each start."""
    began = time.monotonic()
    deadline = began + seconds

    def work(worker):
        starts = []
        while time.monotonic() < deadline:
            log = folder / f"seed{seed}-worker{worker}-{len(starts)}.log"
            started = time.monotonic()
            failed_after = fuzz_until_failure(fuzzer, seed * 100_000 + worker * 10_000 + len(starts), log, began, deadline)
            if failed_after is None and time.monotonic() < min(started + 2, deadline):
                raise SystemExit(f"the fuzzer stopped at once, see {log}")
            counts = COUNTS.findall(log.read_text())
            starts.append(dict(seed=seed, log=log.name, seconds=failed_after, programs=int(counts[-1][0]) if counts else 0,
                               rejected=int(counts[-1][3]) if counts else 0))
        return starts

    with ThreadPoolExecutor(workers) as pool:
        return [start for starts in pool.map(work, range(workers)) for start in starts]
