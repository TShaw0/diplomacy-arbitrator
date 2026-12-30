"""Step 1: read a Diplomacy .map file and report errors. Usage: python mapfile.py FILE"""
import re
import sys
from dataclasses import dataclass, field

TYPES = {"inland", "coastal", "island", "sea"}
MARKS = {"land", "coast", "water"}
NAME = re.compile(r"[A-Z0-9_]+")
ENTRY = re.compile(r"(\S+?)\(([^)]*)\)")


@dataclass
class Space:
    name: str
    kind: str
    coasts: list = field(default_factory=list)
    noconvoy: bool = False


@dataclass
class Map:
    spaces: dict = field(default_factory=dict)  # name -> Space
    links: dict = field(default_factory=dict)   # (from, to) -> (mark, is_bridge)
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


def node(text):
    """Normalise 'spa/NC' to 'SPA/nc'."""
    name, slash, coast = text.partition("/")
    return name.upper() + slash + coast.lower()


def parse(text):
    """First pass: turn the text into spaces and one-way connections."""
    m, section = Map(), None
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue

        def error(message):
            m.errors.append(f"line {number}: {message}")

        if line.startswith("["):
            section = line.lower()
            if section not in ("[spaces]", "[connections]"):
                m.warnings.append(f"line {number}: {section} is not read yet")
        elif section == "[spaces]":
            read_space(m, line.split(), error)
        elif section == "[connections]":
            read_connections(m, line, error)
        elif section is None:
            error("text appears before the first [section]")
    return m


def read_space(m, words, error):
    if len(words) < 2:
        return error("expected: NAME TYPE [options]")
    name, kind = words[0].upper(), words[1].lower()
    if not NAME.fullmatch(name):
        return error(f"bad space name {name}")
    if kind not in TYPES:
        return error(f"unknown type {kind}")
    if name in m.spaces:
        return error(f"{name} is declared twice")
    space = Space(name, kind)
    for option in words[2:]:
        option = option.lower()
        if option == "noconvoy":
            space.noconvoy = True
        elif option.startswith("coasts="):
            space.coasts = [c for c in option[7:].split(",") if c]
        else:
            error(f"unknown option {option}")
    if space.coasts and kind not in ("coastal", "island"):
        error(f"{name}: only coastal or island spaces can have named coasts")
    m.spaces[name] = space


def read_connections(m, line, error):
    source, colon, rest = line.partition(":")
    if not colon:
        return error("expected: NAME: OTHER(mark) ...")
    source = node(source.strip())
    if ENTRY.sub("", rest).strip():
        error(f"could not read '{ENTRY.sub('', rest).strip()}' (missing mark?)")
    for target, marks in ENTRY.findall(rest):
        target = node(target)
        words = [w.strip().lower() for w in marks.split(",")]
        mark = [w for w in words if w in MARKS]
        if len(mark) != 1 or any(w not in MARKS | {"bridge"} for w in words):
            error(f"{source}->{target}: bad mark ({marks})")
        elif (source, target) in m.links:
            error(f"{source}->{target} is listed twice")
        else:
            m.links[source, target] = (mark[0], "bridge" in words)


def check(m):
    """Second pass: rules that need the whole file."""
    used = set()
    for (a, b), value in m.links.items():
        ends, bad = [], False
        for end in (a, b):
            name, _, coast = end.partition("/")
            space = m.spaces.get(name)
            if space is None:
                m.errors.append(f"{a}->{b}: {name} is not declared")
                bad = True
                continue
            if coast and coast not in space.coasts:
                m.errors.append(f"{a}->{b}: {name} has no coast '{coast}'")
            if space.coasts and bool(coast) == (value[0] == "land"):
                m.errors.append(f"{a}->{b}: use {name}/coast for coast and water, "
                                f"plain {name} for land")
            used.add(end)
            ends.append(space)
        if bad:
            continue
        if ends[0] is ends[1]:
            m.errors.append(f"{a}->{b}: a space cannot connect to itself")
        kinds = {s.kind for s in ends}
        mark = value[0]
        if (mark == "water") != ("sea" in kinds):
            m.errors.append(f"{a}->{b}: 'water' is required with a sea, and only then")
        if mark == "coast" and "inland" in kinds:
            m.errors.append(f"{a}->{b}: an inland space has no coast")
        if (b, a) not in m.links:
            m.errors.append(f"{a} lists {b}, but {b} does not list {a}")
        elif m.links[b, a] != value and a < b:
            m.errors.append(f"{a} and {b} give different marks")

    names_used = {end.split("/")[0] for end in used}
    for space in m.spaces.values():
        if space.name not in names_used:
            m.warnings.append(f"{space.name} has no connections")
        for coast in space.coasts:
            if f"{space.name}/{coast}" not in used:
                m.errors.append(f"{space.name}/{coast} has no connections")
    if not m.spaces:
        m.errors.append("no spaces declared")
    return m


def load(path):
    with open(path, encoding="utf-8-sig") as handle:
        return check(parse(handle.read()))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python mapfile.py FILE.map")
    result = load(sys.argv[1])
    for message in result.errors:
        print("ERROR  ", message)
    for message in result.warnings:
        print("WARNING", message)
    if not result.errors:
        print(f"OK: {len(result.spaces)} spaces (drawability not checked yet)")
    sys.exit(1 if result.errors else 0)
