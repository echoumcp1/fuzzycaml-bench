"""Where things are, and the list of bugs."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = Path(os.environ.get("FUZZYCAML_BENCH_WORK", ROOT / "work")).resolve()
SOURCE = WORK / "oxcaml"
INSTALL = WORK / "install"
COMPILERS = WORK / "compilers"
SWITCH = WORK / "switch"

OXCAML = "https://github.com/oxcaml/oxcaml"
OXCAML_COMMIT = "a0f4c610e3eaa9612c29b199023697f573ade1a0"

# The compiler that has none of the bugs.
CONTROL = "control"

BUGS = json.loads((ROOT / "bugs.json").read_text())
GROUPS = list(dict.fromkeys(bug["group"] for bug in BUGS))


def bugs_in(group):
    return [bug["id"] for bug in BUGS if bug["group"] == group]


def environment(**extra):
    """The environment without variables that point the compiler to another OCaml."""
    foreign = ("OCAML", "CAML", "OPAM")
    kept = {name: value for name, value in os.environ.items() if not name.startswith(foreign)}
    return {**kept, "OCAMLLIB": str(INSTALL / "lib/ocaml"), **{name: str(value) for name, value in extra.items()}}


def require_compilers(names):
    missing = [name for name in names if not (COMPILERS / name).exists()]
    if missing:
        raise SystemExit(f"not in {COMPILERS}: {' '.join(missing)}. Run compilers.py first.")
