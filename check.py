"""check.py [BUG...]: checks that each bug shows. Its reproducer must behave differently with the bug than with
the control compiler, for its own flags or for one of FLAG_SETS.

We did not use ocamltest because it compares a program with its expected output, and here the control compiler shows
what is right."""
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from programs import call, compile_c, compile_files
from settings import BUGS, CONTROL, ROOT, require_compilers

LIBRARIES = (
    "-extension-universe alpha -I +stdlib_stable -I +stdlib_upstream_compatible -I +stdlib_beta -I +unix "
    "unix.cmxa stdlib_stable.cmxa stdlib_upstream_compatible.cmxa stdlib_beta.cmxa"
).split()
FLAG_SETS = [
    "", "-O3", "-Oclassic", "-O3 -flambda2-reaper -flambda2-expert-can-inline-recursive-functions",
    "-O2 -dflambda-heavy-invariants -dcfg-invariants -dcmm-invariants",
    "-O3 -flambda2-match-in-match -flambda2-join-algorithm n-way", "-O3 -vectorize",
    "-O3 -dcfg-invariants -regalloc-validate -regalloc gi",
]
OBJECT = {".ml": ".cmx", ".c": ".o"}


def split_files(source):
    """[(name, own flags, text)]. A reproducer with several files starts each one with `(* FILE name flags *)`."""
    parts = re.split(r"^\(\* FILE (\S+) ?(.*?) ?\*\)\n", source, flags=re.M)
    return list(zip(parts[1::3], parts[2::3], parts[3::3])) or [("prog.ml", "", source)]


def behaviour(compiler, source, flags, folder):
    folder.mkdir(parents=True)
    files = split_files(source)
    for name, _, text in files:
        (folder / name).write_text(text)
    objects = []
    for name, own_flags, _ in files[:-1]:
        if name.endswith(".c"):
            compile_c(name, folder)
        elif problem := compile_files(compiler, [*LIBRARIES, *(own_flags or flags).split(), "-c"], [name], folder):
            return problem
        if Path(name).suffix in OBJECT:
            objects.append(Path(name).with_suffix(OBJECT[Path(name).suffix]).name)
    name, own_flags, _ = files[-1]
    options = [*LIBRARIES, *(own_flags or flags).split(), "-o", "prog.exe"]
    if problem := compile_files(compiler, options, [*objects, name], folder):
        return problem
    if not (folder / "prog.exe").exists():
        return "compiled", ""
    result = call([folder / "prog.exe"], folder, 30)
    return ("timeout", "") if result is None else ("ran", f"exit {result[0]}: {result[1][-4000:]}")


def shows(bug):
    """The first reproducer and flags for which the bug shows, or None."""
    reproducers = [ROOT / f"reproducers/{bug}.ml", ROOT / f"reproducers/{bug}b.ml"]
    with tempfile.TemporaryDirectory() as folder:
        for reproducer in filter(Path.exists, reproducers):
            source = reproducer.read_text()
            for number, flags in enumerate(dict.fromkeys([*re.findall(r"^\(\* FLAGS (.*?) \*\)", source, re.M), *FLAG_SETS])):
                place = Path(folder, reproducer.stem, str(number))
                buggy = behaviour(bug, source, flags, place / "buggy")
                control = behaviour(CONTROL, source, flags, place / "control")
                if buggy != control and "timeout" not in (buggy[0], control[0]):
                    return reproducer.name, flags, buggy, control
    return None


def short(result):
    return " ".join(": ".join(result).split())[:90]


def require_working_control():
    with tempfile.TemporaryDirectory() as folder:
        result = behaviour(CONTROL, "let () = print_int 3", "", Path(folder, "control"))
    if result != ("ran", "exit 0: 3"):
        raise SystemExit(f"the control compiler does not work: {short(result)}")


if __name__ == "__main__":
    bugs = sys.argv[1:] or [bug["id"] for bug in BUGS]
    require_compilers([CONTROL, *bugs])
    require_working_control()
    hidden = []
    with ThreadPoolExecutor(3) as pool:
        for bug, found in zip(bugs, pool.map(shows, bugs)):
            if found:
                reproducer, flags, buggy, control = found
                print(f"{bug}: {reproducer} [{flags}] gives '{short(buggy)}' in place of '{short(control)}'", flush=True)
            else:
                hidden.append(bug)
                print(f"{bug}: DOES NOT SHOW", flush=True)
    print(f"{len(bugs) - len(hidden)} of {len(bugs)} bugs show")
    sys.exit(bool(hidden))
