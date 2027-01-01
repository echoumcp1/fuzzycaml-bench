"""Finds which bug is behind a failure. FuzzyCaml saves a script that repeats it. The script runs again with the control
compiler and with the compiler of each bug in place of the one that was fuzzed: each has its own switches, and
[switches] maps its name to the folder that has them.

The script repeats one failing setting. If the program also hits a second bug with another setting, that one is not
counted."""
import re
import subprocess
import tempfile
from pathlib import Path

from settings import BUGGIFY, CONTROL, environment

# Some failures do not repeat each time. Others depend on where values are in memory, which changes with the length of the
# path of the program. Each try uses a path of another length.
PATH_LENGTHS = (1, 20, 40, 60)
# FuzzyCaml stops a compiler after 120 seconds of CPU time or 600 seconds of real time. A script needs more time than that.
SECONDS_PER_SCRIPT = 900


def output(script, fuzzed, switches, folder, **variables):
    """What the script prints with [switches] in place of the switches [fuzzed], without what differs from run to run.
    None after a timeout."""
    script = script.replace(f"{fuzzed}/", f"{switches}/")
    # The script makes a folder with a random name. This name is in the path of the program, and it changes the order in
    # which Flambda 2 prints its sets in a crash. With a relative path such as "./././.", all runs in [folder] compile the
    # same path. It is about as long as the name of [folder].
    script = re.sub(r"^dir=\$\(mktemp .*$", "dir=." + "/." * (len(folder.name) // 2), script, flags=re.M)
    place = Path(tempfile.mkdtemp(dir=folder))
    path = place / "failure.sh"
    path.write_text(script, encoding="latin-1")
    try:
        done = subprocess.run(["bash", path], cwd=place, env=environment(TMPDIR=place, **variables), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=SECONDS_PER_SCRIPT)
    except subprocess.TimeoutExpired:
        return None
    lines = done.stdout.decode("latin-1").splitlines()
    # bash and the linker add lines with process numbers and paths. The debug runtime prints how much each minor GC
    # promoted, which depends on the length of the path of ocamlrun.
    kept = [line for line in lines if not re.search(r"failure\.sh: line|^The program is in|^ld: |^Promoted \d+ bytes", line)]
    # The assembler file and the .dot file of a register allocation error have random names.
    return [re.sub(r"camlasm\w+|_[0-9a-f]{6}(?=\.dot\b)", "", re.sub(r"\S*/", "", line)) for line in kept]


def program_size(script):
    """The bytes of the largest version of the program in the script."""
    return max(len(source) for source in re.findall(r"\.ml\" <<'END_OF_FILE'\n(.*?)\nEND_OF_FILE", script, re.S))


def blame(script, switches, fuzzed, bugs, buggified, explained, pool):
    """The bugs that explain the failure. [explained] maps what the script printed to the bugs that were behind it
    before. They are tried first, because a run can have hundreds of failures of one bug. [buggified] are the bugs of
    [bugs] that `Misc.buggify` enables."""
    with tempfile.TemporaryDirectory() as root:
        for length in PATH_LENGTHS:
            folder = Path(root) / ("x" * length)
            folder.mkdir()
            control = output(script, switches[fuzzed], switches[CONTROL], folder)
            observed = output(script, switches[fuzzed], switches[fuzzed], folder)
            # A script that was stopped shows only that the machine was busy, so it is no evidence for a bug.
            if None in (observed, control) or observed == control:
                continue
            # If the control compiler does not print the same again, every bug would differ from it.
            if output(script, switches[fuzzed], switches[CONTROL], folder) == control:
                break
        else:
            return []
        happened = next((line for line in observed if re.search(r"rror|xception|ssert|^exit [1-9]", line)), "")
        happened = re.sub(r"\d+", "N", happened)[:120]
        likely = [bug for bug in bugs if bug in explained[happened]]
        for candidates in (likely, bugs):
            results = dict(zip(candidates, pool.map(lambda bug: output(script, switches[fuzzed], switches[bug], folder), candidates)))
            same = [bug for bug, result in results.items() if result == observed]
            differ = [bug for bug, result in results.items() if result not in (control, None)]
            if same or (differ and candidates is bugs):
                explained[happened] |= set(same or differ)
                return sorted(same or differ)

        # The failure needs several bugs together. The buggified ones can be disabled one at a time.
        def without(bug):
            others = " ".join(other for other in buggified if other != bug)
            return output(script, switches[fuzzed], switches[fuzzed], folder, **{BUGGIFY: others})

        return sorted(bug for bug, result in zip(buggified, pool.map(without, buggified)) if result == control)
