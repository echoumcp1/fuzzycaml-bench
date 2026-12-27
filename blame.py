"""Finds which bug is behind a failure: the program runs again with the control compiler and with the compiler of each bug."""
import re
import tempfile
from pathlib import Path

from programs import call, compile_files
from settings import CONTROL

# FuzzyCaml writes this line between the files of a program.
FILE_BOUNDARY = "(* module boundary *)\n"
# Some bugs do not show each time.
TRIES = 5


def failures(log):
    """(program, [(flags, OCAMLRUNPARAM, what happened)]) of a FuzzyCaml log, for the native compilers that failed."""
    commands = {name: command.split()[1:] for name, command in re.findall(r"^backend bugs/(\S+): (.*)$", log, re.M)}
    results, _, report = log.partition("--- Failure ---")
    program = report.split("\n", 1)[1]
    end = re.search(r"^Exception: |^--- bugs/|^rerun with", program, re.M)
    program = program[: end.start()].strip() + "\n"
    groups = []
    for chunk in re.split(r"^--- (?=bugs/)", results, flags=re.M)[1:]:
        header, _, output = chunk.partition("\n")
        backends, _, status = header.rpartition(": ")
        groups.append((re.split(r", (?=bugs/)", backends), status, re.sub(r"\S*/", "", output)))
    # The bytecode compiler has none of the bugs, so the backends that agree with it are right.
    right = next((group for group in groups if any(name.startswith("bugs/ocamlc") for name in group[0])), None)
    failed = []
    for backends, status, output in (group for group in groups if group is not right):
        error = re.search(r"^.*(?:rror|xception|ssert).*$", output, re.M)
        happened = re.sub(r"camlasm\w+|\d+", "N", status + (error[0] if error else ""))[:120]
        for backend in backends:
            name, toggles, run_param = re.match(r"bugs/(\S+)(.*?)(?: \[([^\]]*)\])?$", backend).groups()
            if name.startswith("ocamlopt") and name in commands:
                debug = ["-runtime-variant", "d"] if "(debug runtime)" in toggles else []
                flags = commands[name] + toggles.replace("(debug runtime)", "").split() + debug
                # The stubs only matter to compilers without vector instructions.
                failed.append(([flag for flag in flags if not flag.endswith("neon_stubs.o")], run_param or "", happened))
    return program, failed


def behaviour(compiler, program, flags, run_param, folder, unlike=None):
    """What the program does. With [unlike], it runs up to TRIES times, until it does something else than that."""
    folder.mkdir()
    files, opened = [], ""
    *modules, main = program.split(FILE_BOUNDARY)
    for number, text in enumerate(modules, 1):
        (folder / f"m{number}.ml").write_text(opened + text)
        opened += f"open M{number}\n"
        files.append(f"m{number}.ml")
    (folder / "prog.ml").write_text(opened + main)
    if problem := compile_files(compiler, [*flags, "-o", "prog.exe"], [*files, "prog.ml"], folder):
        return problem
    for _ in range(TRIES if unlike else 1):
        result = call(["/usr/bin/env", f"OCAMLRUNPARAM={run_param}", "./prog.exe"], folder, 20)
        happened = ("timeout", "") if result is None else ("ran", f"exit {result[0]}: {result[1][-4000:]}")
        if happened != unlike:
            break
    return happened


def blame(log, buggy_compiler, bugs, explained, pool):
    """(bugs that explain the failure, size of the program in bytes). [explained] maps what happened to the bugs that
    were behind it before. They are tried first, because a run can have hundreds of failures of one bug."""
    program, failed = failures(log)
    found, seen = set(), set()
    for flags, run_param, happened in failed:
        if happened in seen:
            continue
        seen.add(happened)
        with tempfile.TemporaryDirectory() as folder:

            def run(compiler, unlike=None):
                place = Path(tempfile.mkdtemp(dir=folder), "program")
                return behaviour(compiler, program, flags, run_param, place, unlike)

            control = run(CONTROL)
            observed = run(buggy_compiler, unlike=control)
            if control[0] == "timeout" or observed == control:
                continue
            likely = [bug for bug in bugs if bug in explained[happened]]
            for candidates, unlike in ((likely, None), (bugs, None), (bugs, control)):
                results = zip(candidates, pool.map(lambda bug: run(bug, unlike), candidates))
                differ = {bug: result for bug, result in results if result != control and result[0] != "timeout"}
                same = {bug for bug, result in differ.items() if result == observed}
                if same or (differ and candidates is bugs):
                    found |= same or set(differ)
                    explained[happened] |= same or set(differ)
                    break
    return sorted(found), len(program.encode())
