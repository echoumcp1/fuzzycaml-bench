"""Builds the compilers of the benchmark.

  compilers.py setup              get the compiler, apply patches/fixes.patch, build and install it in work/
  compilers.py build              build the control compiler, one compiler for all buggified bugs, one for each
                                  other bug, and one for each group
  compilers.py build NAME...      build only these bugs or groups

`--compiler ocaml` does this for OCaml in place of OxCaml.
"""
import argparse
import os
import re
import shutil
import subprocess

from settings import BUGGIFIED, CONTROL, TARGETS, add_target_option, environment


def run(build, *command, **options):
    env = {**environment(), **options.pop("env", {})}
    return subprocess.run([str(word) for word in command], cwd=build.source, env=env, **options)


def setup(target, build):
    if build.source.exists():
        raise SystemExit(f"{build.source} exists already")
    build.source.mkdir(parents=True)
    run(build, "git", "init", "-q", check=True)
    run(build, "git", "fetch", "-q", "--depth", "1", target.url, target.commit, check=True)
    run(build, "git", "checkout", "-q", "FETCH_HEAD", check=True)
    # The index holds the control sources, so that `git checkout -- .` removes a bug again.
    run(build, "git", "apply", "--index", target.folder / "patches/fixes.patch", check=True)
    options = [*build.configure, f"--prefix={build.install}"]
    if target.name == "oxcaml":
        options.append(f"--with-dune={shutil.which('dune') or exit('dune is not in PATH')}")
        run(build, "autoconf", check=True)
    run(build, "./configure", *options, check=True)
    if target.name == "ocaml":
        # Bugs put back together can leave code unused, and OCaml's Makefile treats that warning as an error.
        flags = build.source / "Makefile.build_config"
        flags.write_text(flags.read_text().replace("-warn-error +a", ""))
    run(build, "make", f"-j{os.cpu_count()}", check=True)
    run(build, "make", "install", check=True)
    # A second copy of the installation, of several gigabytes.
    shutil.rmtree(build.source / "_install", ignore_errors=True)


# The files that replace those of the installation, and where the build puts them.
OXCAML_FILES = {"ocamlopt.opt": "boot_ocamlopt.exe", "ocamlc.opt": "main_native.exe"}
OXCAML_RUNTIME = ["ocamlrun", "ocamlrund", *(f"lib{kind}run{variant}.a" for kind in ("asm", "caml") for variant in ("", "d", "_pic"))]


def oxcaml_toplevel(build, architecture):
    """Builds the toplevel `ocaml`. Returns (what went wrong, its file)."""
    # OxCaml compiles its toplevel with the ocamlc that it has just built. That one has the bugs, so the control compiler
    # does it here. The toplevel then has the bugs in its own compiler, but it is not miscompiled.
    main = (build.source / "duneconf/main.ws").read_text()
    for built, installed in (("_bootinstall/bin", "bin"), ("default/stdlib/build", "lib/ocaml")):
        main = main.replace(f"{build.source}/_build/{built}", f"{build.install}/{installed}")
    workspace = build.source / "duneconf/toplevel.ws"
    workspace.write_text(main)
    file = build.source / "_build/main/toplevel/byte/bytetop"
    built = run(build, "dune", "build", "--root", ".", f"--workspace={workspace}", file.relative_to(build.source), env=dict(ARCH=architecture), capture_output=True, text=True)
    if built.returncode:
        return built.stderr[-2000:], None
    # The C libraries of the installation have a suffix in their names, and `make install` adds it to the toplevel.
    toplevel = build.source / "_build/ocaml"
    toplevel.unlink(missing_ok=True)
    shutil.copy(file, toplevel)
    run(build, "_build/main/tools/merge_archives.exe", "-suffixed", toplevel, check=True)
    return None, toplevel


def oxcaml_files(build):
    """Builds ocamlc, ocamlopt, the toplevel and the runtime, if the bug changes them. Returns (what went wrong, {name: new file})."""
    # Without ARCH, dune builds a compiler for amd64.
    architecture = re.search(r"^ARCH=(\w+)", (build.source / "Makefile.config").read_text(), re.M)[1]
    changed = run(build, "git", "diff", "--name-only", capture_output=True, text=True, check=True).stdout.split()
    files = {}
    if not changed or any(not path.startswith("runtime/") for path in changed):
        files |= OXCAML_FILES
    if any(path.startswith("runtime/") for path in changed):
        files |= {name: f"runtime/{name}" for name in OXCAML_RUNTIME}
    built = run(build, "dune", "build", "--root", ".", *(f"./{path}" for path in files.values()), env=dict(ARCH=architecture), capture_output=True, text=True)
    if built.returncode:
        return built.stderr[-2000:], None
    built_files = {name: build.source / "_build/default" / path for name, path in files.items()}
    if "ocamlc.opt" in files:
        problem, built_files["ocaml"] = oxcaml_toplevel(build, architecture)
        if problem:
            return problem, None
    return None, built_files


def make(build, *targets):
    # The control compiler compiles the buggy one, so that no bug changes the compiler itself.
    control = f"{build.install}/bin/ocamlopt.opt -nostdlib -I ./stdlib -I otherlibs/dynlink"
    return run(build, "make", f"-j{os.cpu_count()}", f"CAMLOPT={control}", *targets, capture_output=True, text=True)


def ocaml_files(build):
    """Builds ocamlc, ocamlopt, the toplevel and the runtime, if the bug changes them. Returns (what went wrong, {name: new file})."""
    runtime = run(build, "git", "diff", "--", "runtime", capture_output=True, check=True).stdout
    # A compiler with a bug in its own runtime would fail for programs that do not show the bug.
    run(build, "git", "checkout", "-q", "--", "runtime", check=True)
    files = []
    if run(build, "git", "diff", "--quiet").returncode:
        # A patch can use a module that the file did not use before, and .depend is a file of the repository.
        built = make(build, "depend")
        if not built.returncode:
            built = make(build, "ocamlc.opt", "ocamlopt.opt", "ocaml")
        if built.returncode:
            return built.stderr[-2000:], None
        files += [build.source / name for name in ("ocamlc.opt", "ocamlopt.opt", "ocaml")]
    if runtime:
        run(build, "git", "apply", "-", input=runtime, check=True)
        built = make(build, "runtime-all", "runtime-allopt")
        if built.returncode:
            return built.stderr[-2000:], None
        files += [path for pattern in ("lib*run*.a", "ocamlrun", "ocamlrund") for path in (build.source / "runtime").glob(pattern)]
    return None, {path.name: path for path in files}


def changed_files(patch):
    return re.findall(r"^\+\+\+ b/(\S+)|^--- a/(\S+)", patch.read_text(), re.M)


def patches_of(target, name):
    if name == CONTROL:
        return []
    # A group has all buggified bugs, and enables its own. So it differs from BUGGIFIED only by its other bugs.
    buggified = target.buggified if name == BUGGIFIED or name in target.groups else []
    others = [bug for bug in target.bugs_in(name) if bug not in target.buggified]
    function = [target.folder / "patches/buggify.patch"] if buggified else []
    return function + [target.patch(bug) for bug in [*buggified, *others]]


def build_one(target, build, name):
    """Builds the compiler [name] from the control sources. Returns what went wrong, or None."""
    patches = patches_of(target, name)
    touched = sorted({path for patch in patches for paths in changed_files(patch) for path in paths if path})
    result = build.compilers / name
    try:
        for patch in patches:
            # Two bugs can change neighbouring lines, which `git apply` refuses.
            applied = run(build, "patch", "-p1", "-F3", "-s", "-f", "--no-backup-if-mismatch", "-r", "-", "-i", patch, capture_output=True)
            if applied.returncode:
                return f"{patch.name} does not apply"
        problem, files = (oxcaml_files if target.name == "oxcaml" else ocaml_files)(build)
        if problem:
            return problem
        result.parent.mkdir(parents=True, exist_ok=True)
        if result.is_dir():
            shutil.rmtree(result)
        result.unlink(missing_ok=True)
        result.mkdir()
        for file_name, file in files.items():
            shutil.copy(file, result / file_name)
    finally:
        run(build, "git", "checkout", "-q", "--", ".", check=True)
        if touched:
            run(build, "git", "clean", "-fq", "--", *touched, check=True)


def build_all(target, names):
    bugs = [bug["id"] for bug in target.bugs]
    unknown = set(names) - {CONTROL, BUGGIFIED, *bugs, *target.groups}
    if unknown:
        raise SystemExit(f"unknown: {', '.join(sorted(unknown))}")
    failed = []
    for build in target.builds:
        if run(build, "git", "diff", "--quiet").returncode:
            raise SystemExit(f"{build.source} has changes that are not from patches/fixes.patch")
        for name in dict.fromkeys(target.compiler(name) for name in names or [CONTROL, *bugs, *target.groups]):
            problem = build_one(target, build, name)
            print(f"{build.switch} {name}:", problem or "built", flush=True)
            failed += [name] if problem else []
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["setup", "build"])
    parser.add_argument("names", nargs="*")
    add_target_option(parser)
    arguments = parser.parse_intermixed_args()
    target = TARGETS[arguments.compiler]
    if arguments.command == "setup":
        for build in target.builds:
            setup(target, build)
    else:
        build_all(target, arguments.names)
