"""check.py [--compiler ocaml] [BUG...]: checks that each bug shows. Its reproducer must behave differently with the
bug than with the control compiler, for its own flags or for one of FLAG_SETS.

We did not use ocamltest because it compares a program with its expected output, and here the control compiler shows
what is right."""
import argparse
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from programs import call, compile_c, compile_files
from settings import CONTROL, TARGETS, add_target_option
from switches import make_switches

LIBRARIES = {"oxcaml": (
    "-extension-universe alpha -I +stdlib_stable -I +stdlib_upstream_compatible -I +stdlib_beta -I +unix "
    "unix.cmxa stdlib_stable.cmxa stdlib_upstream_compatible.cmxa stdlib_beta.cmxa"
), "ocaml": "-I +unix unix.cmxa -I +threads threads.cmxa"}
# An OCaml without flambda ignores the flambda flags. BYTECODE stands for ocamlc.
FLAG_SETS = {"oxcaml": [
    "", "-O3", "-Oclassic", "-O3 -flambda2-reaper -flambda2-expert-can-inline-recursive-functions",
    "-O2 -dflambda-heavy-invariants -dcfg-invariants -dcmm-invariants",
    "-O3 -flambda2-match-in-match -flambda2-join-algorithm n-way", "-O3 -vectorize",
    "-O3 -dcfg-invariants -regalloc-validate -regalloc gi",
], "ocaml": [
    "", "-dcmm-invariants -dflambda-invariants", "-O3", "-Oclassic", "-O3 -unbox-closures -inline 1000 -rounds 4",
    "-inline 1000 -unsafe", "-linscan", "-g", "BYTECODE", "BYTECODE -g",
]}
# The files that ocamlopt and ocamlc make from a source file.
OBJECT = {"ocamlopt": {".ml": ".cmx", ".c": ".o"}, "ocamlc": {".ml": ".cmo", ".c": ".o"}}


def split_files(source):
    """[(name, own flags, text)]. A reproducer with several files starts each one with `(* FILE name flags *)`."""
    parts = re.split(r"^\(\* FILE (\S+) ?(.*?) ?\*\)\n", source, flags=re.M)
    return list(zip(parts[1::3], parts[2::3], parts[3::3])) or [("prog.ml", "", source)]


def behaviour(target, switch, source, flags, folder):
    folder.mkdir(parents=True)
    tool = "ocamlc" if flags.split()[:1] == ["BYTECODE"] else "ocamlopt"
    flags = flags.removeprefix("BYTECODE")
    libraries = LIBRARIES[target.name].split()
    if tool == "ocamlc":
        libraries = [word.replace(".cmxa", ".cma") for word in libraries] + ["-custom"]
    files = split_files(source)
    for name, _, text in files:
        (folder / name).write_text(text)
    objects = []
    for name, own_flags, _ in files[:-1]:
        if name.endswith(".c"):
            compile_c(name, switch / "lib/ocaml", folder)
        elif problem := compile_files(switch / "bin" / tool, [*libraries, *(own_flags or flags).split(), "-c"], [name], folder):
            return problem
        if Path(name).suffix in OBJECT[tool]:
            objects.append(Path(name).with_suffix(OBJECT[tool][Path(name).suffix]).name)
    name, own_flags, _ = files[-1]
    options = [*libraries, *(own_flags or flags).split(), "-o", "prog.exe"]
    if problem := compile_files(switch / "bin" / tool, options, [*objects, name], folder):
        return problem
    if not (folder / "prog.exe").exists():
        return "compiled", ""
    result = call([folder / "prog.exe"], folder, 30)
    return ("timeout", "") if result is None else ("ran", f"exit {result[0]}: {result[1][-4000:]}")


def shows(target, bug):
    """The first reproducer, build and flags for which the bug shows, or None."""
    reproducers = [target.folder / f"reproducers/{bug}.ml", target.folder / f"reproducers/{bug}b.ml"]
    with tempfile.TemporaryDirectory() as folder:
        switches = [make_switches(Path(folder, name), target, name) for name in (bug, CONTROL)]
        for reproducer in filter(Path.exists, reproducers):
            source = reproducer.read_text()
            own = re.findall(r"^\(\* FLAGS (.*?) \*\)", source, re.M)
            for number, flags in enumerate(dict.fromkeys([*own, *FLAG_SETS[target.name]])):
                for with_bug, without in zip(*switches):
                    place = Path(folder, "programs", reproducer.stem, str(number), with_bug.name)
                    buggy = behaviour(target, with_bug, source, flags, place / "buggy")
                    control = behaviour(target, without, source, flags, place / "control")
                    if buggy != control and "timeout" not in (buggy[0], control[0]):
                        return reproducer.name, f"{with_bug.name} {flags}".strip(), buggy, control
    return None


def short(result):
    return " ".join(": ".join(result).split())[:90]


def require_working_control(target):
    with tempfile.TemporaryDirectory() as folder:
        for switch in make_switches(Path(folder, "switches"), target, CONTROL):
            result = behaviour(target, switch, "let () = print_int 3", "", Path(folder, "control", switch.name))
            if result != ("ran", "exit 0: 3"):
                raise SystemExit(f"the control compiler does not work: {short(result)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bugs", nargs="*")
    add_target_option(parser)
    arguments = parser.parse_intermixed_args()
    target = TARGETS[arguments.compiler]
    bugs = arguments.bugs or [bug["id"] for bug in target.bugs]
    target.require_compilers([CONTROL, *bugs])
    require_working_control(target)
    hidden = []
    with ThreadPoolExecutor(3) as pool:
        for bug, found in zip(bugs, pool.map(lambda bug: shows(target, bug), bugs)):
            if found:
                reproducer, flags, buggy, control = found
                print(f"{bug}: {reproducer} [{flags}] gives '{short(buggy)}' in place of '{short(control)}'", flush=True)
            else:
                hidden.append(bug)
                print(f"{bug}: DOES NOT SHOW", flush=True)
    print(f"{len(bugs) - len(hidden)} of {len(bugs)} bugs show")
    sys.exit(bool(hidden))
