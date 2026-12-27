"""Builds the compilers of the benchmark.

  compilers.py setup              get OxCaml, apply patches/fixes.patch, build and install it in work/install
  compilers.py build              build the control compiler, one compiler for each bug, and one for each group
  compilers.py build NAME...      build only these bugs or groups
"""
import argparse
import os
import re
import shutil
import subprocess

from settings import BUGS, COMPILERS, CONTROL, GROUPS, INSTALL, OXCAML, OXCAML_COMMIT, ROOT, SOURCE, bugs_in, environment

CONFIGURE = [
    "--enable-middle-end=flambda2", "--enable-runtime5", "--enable-stack-checks", "--enable-poll-insertion",
    "--enable-multidomain", "--disable-warn-error",
]


def architecture():
    """The value of ARCH in Makefile.config. Without it, dune builds a compiler for amd64."""
    return re.search(r"^ARCH=(\w+)", (SOURCE / "Makefile.config").read_text(), re.M)[1]


def run(*command, **options):
    env = {**environment(), **options.pop("env", {})}
    del env["OCAMLLIB"]
    return subprocess.run([str(word) for word in command], cwd=SOURCE, env=env, **options)


def setup():
    if SOURCE.exists():
        raise SystemExit(f"{SOURCE} exists already")
    SOURCE.mkdir(parents=True)
    run("git", "init", "-q", check=True)
    run("git", "fetch", "-q", "--depth", "1", OXCAML, OXCAML_COMMIT, check=True)
    run("git", "checkout", "-q", "FETCH_HEAD", check=True)
    # The index holds the control sources, so that `git checkout -- .` removes a bug again.
    run("git", "apply", "--index", ROOT / "patches/fixes.patch", check=True)
    dune = shutil.which("dune") or exit("dune is not in PATH")
    run("autoconf", check=True)
    run("./configure", *CONFIGURE, f"--prefix={INSTALL}", f"--with-dune={dune}", check=True)
    run("make", f"-j{os.cpu_count()}", check=True)
    run("make", "install", check=True)
    # A second copy of the installation, of several gigabytes.
    shutil.rmtree(SOURCE / "_install")


def changed_files(patch):
    return re.findall(r"^\+\+\+ b/(\S+)|^--- a/(\S+)", patch.read_text(), re.M)


def build(name, bugs):
    """Builds the control sources with [bugs] put back. Returns what went wrong, or None."""
    patches = [ROOT / f"patches/{bug}.diff" for bug in bugs]
    touched = sorted({path for patch in patches for paths in changed_files(patch) for path in paths if path})
    try:
        for patch in patches:
            # Two bugs of a group can change neighbouring lines, which `git apply` refuses.
            applied = run("patch", "-p1", "-F3", "-s", "-f", "--no-backup-if-mismatch", "-r", "-", "-i", patch, capture_output=True)
            if applied.returncode:
                return f"{patch.name} does not apply"
        built = run("dune", "build", "--root", ".", "./boot_ocamlopt.exe", env=dict(ARCH=architecture()), capture_output=True, text=True)
        if built.returncode:
            return built.stderr[-2000:]
        (COMPILERS / name).parent.mkdir(parents=True, exist_ok=True)
        (COMPILERS / name).unlink(missing_ok=True)
        shutil.copy(SOURCE / "_build/default/boot_ocamlopt.exe", COMPILERS / name)
    finally:
        run("git", "checkout", "-q", "--", ".", check=True)
        if touched:
            run("git", "clean", "-fq", "--", *touched, check=True)


def build_all(names):
    bugs = [bug["id"] for bug in BUGS]
    unknown = set(names) - {CONTROL, *bugs, *GROUPS}
    if unknown:
        raise SystemExit(f"unknown: {', '.join(sorted(unknown))}")
    if run("git", "diff", "--quiet").returncode:
        raise SystemExit(f"{SOURCE} has changes that are not from patches/fixes.patch")
    failed = []
    for name in names or [CONTROL, *bugs, *GROUPS]:
        problem = build(name, [] if name == CONTROL else bugs_in(name) if name in GROUPS else [name])
        print(name, problem or "built", flush=True)
        failed += [name] if problem else []
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["setup", "build"])
    parser.add_argument("names", nargs="*")
    arguments = parser.parse_args()
    if arguments.command == "setup":
        setup()
    else:
        build_all(arguments.names)
