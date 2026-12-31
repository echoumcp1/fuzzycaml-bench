"""Makes opam switches for the compilers of the benchmark."""
import re

from settings import SWITCH


def write_script(path, text):
    path.write_text("#!/bin/sh\n" + text)
    path.chmod(0o755)


def replaced_files(build, compiler):
    """The files that [compiler] has in place of those of the control compiler: {name: path}."""
    place = build.compilers / compiler
    if place.is_dir():
        return {path.name: path for path in place.iterdir()}
    # For OxCaml, a compiler is only an ocamlopt.
    return {"ocamlopt.opt": place}


def make_switch(switch, build, compiler, turned_on):
    """Makes the folder [switch]: the installation of [build] with the files of [compiler], and with the bugs
    [turned_on]."""
    replaced = replaced_files(build, compiler)
    library = build.install / "lib/ocaml"
    (switch / "bin").mkdir(parents=True)
    if any(name.endswith(".a") for name in replaced):
        (switch / "lib/ocaml").mkdir(parents=True)
        for path in library.iterdir():
            (switch / "lib/ocaml" / path.name).symlink_to(replaced.get(path.name, path))
        library = switch / "lib/ocaml"
    else:
        (switch / "lib").symlink_to(build.install / "lib")
    for tool in (build.install / "bin").iterdir():
        real = replaced.get(tool.name) or replaced.get(tool.name + ".opt") or tool
        if re.fullmatch(r"ocaml|ocamlc(\..*)?|ocamlopt(\..*)?", tool.name):
            # The toplevel is bytecode, and its first line names the ocamlrun of the installation.
            runtime = f'"{replaced["ocamlrun"]}" ' if tool.name == "ocaml" and "ocamlrun" in replaced else ""
            write_script(switch / "bin" / tool.name, f'{SWITCH}="{" ".join(turned_on)}" OCAMLLIB="{library}" exec {runtime}"{real}" "$@"\n')
        else:
            (switch / "bin" / tool.name).symlink_to(real)
    return switch


def make_switches(folder, target, name):
    """One switch for each build of [target], with the bugs of [name]: a bug, a group or CONTROL."""
    turned_on = [bug for bug in target.bugs_in(name) if bug in target.switched]
    return [make_switch(folder / build.switch, build, target.compiler(name), turned_on) for build in target.builds]


def make_opam(folder, switches):
    """An `opam` that knows only [switches], a dictionary from names to bin folders."""
    folder.mkdir(parents=True)
    write_script(folder / "opam", "\n".join([
        'case "$1 $2 $3" in',
        f'  "switch list "*) printf "%s\\n" {" ".join(switches)} ;;',
        *(f'  "var --switch {name}") echo "{path}" ;;' for name, path in switches.items()),
        "  *) exit 1 ;;", "esac", ""]))
