"""Finds which bug is behind a failure. FuzzyCaml saves a script that repeats it. The script runs again with the control
compiler and with the compiler of each bug in place of the one that was fuzzed.

The script repeats one failing setting. If the program also hits a second bug with another setting, that one is not
counted."""
import re
import subprocess
import tempfile
from pathlib import Path

from settings import COMPILERS, CONTROL, INSTALL, environment

# Some failures do not repeat each time.
TRIES = 3
SECONDS_PER_SCRIPT = 300


def output(script, switch, compiler, folder):
    """What the script prints with [compiler] in place of the ocamlopt of [switch], without what differs from run
    to run. None after a timeout."""
    run_compiler = f'env OCAMLLIB="{INSTALL}/lib/ocaml" "{COMPILERS / compiler}"'
    script = script.replace(f"{switch}/bin/ocamlopt ", run_compiler + " ")
    place = Path(tempfile.mkdtemp(dir=folder))
    path = place / "failure.sh"
    path.write_text(script, encoding="latin-1")
    try:
        done = subprocess.run(["bash", path], env=environment(TMPDIR=place), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=SECONDS_PER_SCRIPT)
    except subprocess.TimeoutExpired:
        return None
    lines = done.stdout.decode("latin-1").splitlines()
    # bash and the linker add lines with process numbers and paths.
    kept = [line for line in lines if not re.search(r"failure\.sh: line|^The program is in|^ld: ", line)]
    return [re.sub(r"camlasm\w+", "camlasm", re.sub(r"\S*/", "", line)) for line in kept]


def program_size(script):
    """The bytes of the largest version of the program in the script."""
    return max(len(source) for source in re.findall(r"\.ml\" <<'END_OF_FILE'\n(.*?)\nEND_OF_FILE", script, re.S))


def blame(script, switch, buggy_compiler, bugs, explained, pool):
    """The bugs that explain the failure. [explained] maps what the script printed to the bugs that were behind it
    before. They are tried first, because a run can have hundreds of failures of one bug."""
    with tempfile.TemporaryDirectory() as folder:
        control = output(script, switch, CONTROL, folder)
        for _ in range(TRIES):
            observed = output(script, switch, buggy_compiler, folder)
            if observed != control:
                break
        else:
            return []
        happened = next((line for line in observed or [] if re.search(r"rror|xception|ssert|^exit [1-9]", line)), "")
        happened = re.sub(r"\d+", "N", happened)[:120]
        likely = [bug for bug in bugs if bug in explained[happened]]
        for candidates in (likely, bugs):
            results = dict(zip(candidates, pool.map(lambda bug: output(script, switch, bug, folder), candidates)))
            same = [bug for bug, result in results.items() if result == observed]
            differ = [bug for bug, result in results.items() if result not in (control, None)]
            if same or (differ and candidates is bugs):
                explained[happened] |= set(same or differ)
                return sorted(same or differ)
    return []
