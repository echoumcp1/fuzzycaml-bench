"""reduce.py PROGRAM.ml TEST: makes a failing program smaller. Writes the result to PROGRAM.small.ml.

TEST is a script that gets the path of a program and exits with 0 if the program still fails in the same way. Let it
check that the compiler accepts the program, and that the failure is the same one. It counts as not failing after a
minute; a shorter limit in the script saves time, because a smaller program can loop forever. If the failure depends on when the
GC runs, call Gc.minor in the program, or most steps will hide it.

It only removes text or puts `(assert false)`, a constant or an inner expression in place of an expression. All results
that compile are as safe as the original."""
import os
import re
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SECONDS_PER_TEST = 60
WORKERS = max(1, (os.cpu_count() or 2) // 2)
STRING = r'"(?:\\.|[^"\\])*"'
CHARACTER = r"'(?:\\[^'\d]|\\\d{3}|\\x[0-9a-fA-F]{2}|\\'|[^'\\])'"
WORD = re.compile(
    rf"{STRING}|{CHARACTER}|0x[\da-fA-F_.]+(?:p[-+]?\d+)?\w?|\d[\d_.]*(?:e[-+]?\d+)?\w?|[A-Za-z_][\w']*#?"
    r"|\[@@?@?[^\]]*\]|[-+*/<>=:|&;#!.~@^$%]+|\S",
    re.S,
)
REPLACEMENTS = ("(assert false)", "()", "0", "true", "[]")


def still_fails(test, program):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "program.ml")
        path.write_text(program)
        run = subprocess.Popen([test, str(path)], cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            return run.wait(SECONDS_PER_TEST) == 0
        except subprocess.TimeoutExpired:
            return False
        finally:
            # Also ends a program that the script started and that loops forever.
            try:
                os.killpg(run.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            run.wait()


def first_failing(candidates, fails, pool):
    """The first candidate that still fails, or None. Tries a few at the same time."""
    for start in range(0, len(candidates), 2 * WORKERS):
        batch = candidates[start : start + 2 * WORKERS]
        for candidate, failing in zip(batch, pool.map(fails, batch)):
            if failing:
                return candidate
    return None


def remove_runs(parts, join, lengths, fails, pool):
    """Removes runs of neighbouring parts, the longest ones first."""
    for length in lengths:
        start = 0
        while start < len(parts):
            starts = range(start, min(start + 2 * WORKERS, len(parts)))
            candidates = [parts[:i] + parts[i + length :] for i in starts]
            smaller = first_failing(candidates, lambda candidate: fails(join(candidate)), pool)
            if smaller is None:
                start = starts.stop
            else:
                start += candidates.index(smaller)
                parts = smaller
    return parts


def expressions(program):
    """The (start, end) of everything in parentheses, the largest first."""
    found, opened = [], []
    for word in WORD.finditer(program):
        if word[0] == "(":
            opened.append(word.start())
        elif word[0] == ")" and opened:
            found.append((opened.pop(), word.end()))
    return sorted(found, key=lambda span: span[0] - span[1])


def simplify_expressions(program, fails, pool):
    while True:
        candidates, spans = [], expressions(program)
        for start, end in spans:
            inner = [program[a:b] for a, b in spans if start < a and b < end][:5]
            candidates += [program[:start] + new + program[end:] for new in (*REPLACEMENTS, *inner) if len(new) < end - start]
        smaller = first_failing(sorted(candidates, key=len), fails, pool)
        if smaller is None:
            return program
        program = smaller


def reduce(program, fails, save, pool):
    """Calls [save] after each step, so that it can be stopped at any time."""
    program = re.sub(r"\(\*[^\"]*?\*\)", "", program)
    lengths = [2**power for power in range(len(program.splitlines()).bit_length(), -1, -1)]
    while True:
        before = program
        program = "\n".join(remove_runs(program.splitlines(), "\n".join, lengths, fails, pool))
        save(program, "removing lines")
        program = simplify_expressions(program, fails, pool)
        save(program, "simplifying expressions")
        if len(program) < 5000:
            words = remove_runs(WORD.findall(program), " ".join, (24, 16, 11, 8, 6, 5, 4, 3, 2, 1), fails, pool)
            if fails(" ".join(words)):
                program = " ".join(words)
            save(program, "removing words")
        if len(program) >= len(before):
            return


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, test = Path(sys.argv[1]), str(Path(sys.argv[2]).resolve())
    original = source.read_text(encoding="latin-1")
    if not still_fails(test, original):
        sys.exit("the program does not fail with this test")

    def save(program, step):
        source.with_suffix(".small.ml").write_text(program + "\n")
        print(f"{len(program)} bytes after {step}", flush=True)

    with ThreadPoolExecutor(WORKERS) as pool:
        reduce(original, lambda program: still_fails(test, program), save, pool)
