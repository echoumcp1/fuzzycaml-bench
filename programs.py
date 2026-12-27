"""Compiles and runs programs with the compilers of the benchmark."""
import re
import signal
import subprocess

from settings import COMPILERS, INSTALL, environment

ERROR = re.compile(r"rror|xception|ssert")


def call(command, folder, seconds):
    """(exit code, output), or None after a timeout."""
    # perl's alarm also ends a program that ignores its parent, and needs no extra tool on macOS.
    limited = ["perl", "-e", "alarm shift; exec @ARGV", seconds, *command]
    done = subprocess.run([str(word) for word in limited], cwd=folder, env=environment(TMPDIR=folder),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    return None if done.returncode == -signal.SIGALRM else (done.returncode, done.stdout)


def error_line(output):
    """The line that names the error, without what differs from run to run."""
    lines = output.splitlines()
    line = next((line for line in lines if ERROR.search(line)), lines[0] if lines else "")
    return re.sub(r"\d+", "N", re.sub(r"\S*/", "", line))[:150]


def compile_files(compiler, flags, files, folder):
    """None if it compiles, else what happened."""
    result = call([COMPILERS / compiler, *flags, "-w", "-a", *files], folder, 120)
    if result is None:
        return "timeout", ""
    code, output = result
    return ("compiler error", error_line(output)) if code else None


def compile_c(file, folder):
    subprocess.run(["cc", "-I", INSTALL / "lib/ocaml", "-w", "-c", file], cwd=folder, check=True)
