"""Where things are, and the lists of bugs."""
import json
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get("FUZZYCAML_BENCH_WORK", ROOT / "work")).resolve()

# The compiler that has none of the bugs.
CONTROL = "control"
# The compiler that has every buggified bug. The environment variable BUGGIFY enables bugs, by their IDs.
BUGGIFIED = "buggified"
BUGGIFY = "BUGGIFY"


@dataclass(frozen=True)
class Build:
    """One configuration of a compiler. FuzzyCaml sees it as the opam switch [switch]."""
    switch: str
    configure: tuple
    source: Path
    install: Path
    compilers: Path


class Target:
    """A compiler to fuzz, with the bugs of the folder [name]."""

    def __init__(self, name, url, commit, builds):
        self.name, self.url, self.commit, self.builds = name, url, commit, builds
        self.folder = ROOT / name
        bugs = self.folder / "bugs.json"
        self.bugs = json.loads(bugs.read_text()) if bugs.exists() else []
        self.groups = list(dict.fromkeys(bug["group"] for bug in self.bugs))
        # The patch of such a bug keeps the fixed code and adds the old code behind `Misc.buggify "<ID>"`.
        self.buggified = [bug["id"] for bug in self.bugs if f'buggify "{bug["id"]}"' in self.patch(bug["id"]).read_text()]

    def patch(self, bug):
        return self.folder / f"patches/{bug}.diff"

    def bugs_in(self, name):
        """The bugs of a group, or the bug [name] itself. The control compiler has none."""
        return [bug["id"] for bug in self.bugs if name in (bug["id"], bug["group"])]

    def compiler(self, name):
        """The folder in work/ of the compiler that has the bugs of [name]."""
        return BUGGIFIED if name in self.buggified else name

    def require_compilers(self, names):
        for build in self.builds:
            if not build.install.exists():
                raise SystemExit(f"{build.install} does not exist. Run compilers.py setup first.")
            needed = dict.fromkeys(self.compiler(name) for name in names)
            missing = [name for name in needed if not (build.compilers / name).exists()]
            if missing:
                raise SystemExit(f"not in {build.compilers}: {' '.join(missing)}. Run compilers.py build first.")


OXCAML_CONFIGURE = (
    "--enable-middle-end=flambda2", "--enable-runtime5", "--enable-stack-checks", "--enable-poll-insertion",
    "--enable-multidomain", "--disable-warn-error",
)
TARGETS = {target.name: target for target in (
    Target("oxcaml", "https://github.com/oxcaml/oxcaml", "a0f4c610e3eaa9612c29b199023697f573ade1a0",
           [Build("bugs", OXCAML_CONFIGURE, WORK / "oxcaml", WORK / "install", WORK / "compilers")]),
    # `configure` decides whether ocamlopt uses flambda, so OCaml needs two builds.
    Target("ocaml", "https://github.com/ocaml/ocaml", "d2b1ec366f6ac85117d5eab76b77b27200fa67ec",
           [Build("bugs", (), WORK / "ocaml", WORK / "ocaml-install", WORK / "ocaml-compilers"),
            Build("bugs-flambda", ("--enable-flambda",), WORK / "ocaml-flambda", WORK / "ocaml-flambda-install",
                  WORK / "ocaml-flambda-compilers")]),
)}


def add_target_option(parser):
    parser.add_argument("--compiler", choices=TARGETS, default="oxcaml", help="the compiler to test (default: oxcaml)")


def environment(**extra):
    """The environment without variables that point the compiler to another OCaml or enable other bugs."""
    foreign = ("OCAML", "CAML", "OPAM", BUGGIFY)
    kept = {name: value for name, value in os.environ.items() if not name.startswith(foreign)}
    return {**kept, **{name: str(value) for name, value in extra.items()}}
