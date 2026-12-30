"""Give every Hermes profile the credentials that the shared config names."""

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

REFERENCE = re.compile(r"\$\{env:([A-Za-z_]\w*)")
ASSIGNMENT = re.compile(r"\s*(?:export\s+)?([A-Za-z_]\w*)\s*=(.*)", re.DOTALL)


def text(path):
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def referenced(*configs):
    lines = "\n".join(text(config) for config in configs).splitlines()
    active = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
    return set(REFERENCE.findall(active))


def unquoted(raw):
    raw = raw.strip()
    if raw[:1] in ("'", '"'):
        body = re.match(r"(['\"])((?:\\.|(?!\1).)*)\1", raw)
        if body:
            return re.sub(r"\\([\\'\"])", r"\1", body.group(2))
    return re.split(r"\s+#", raw, maxsplit=1)[0]


def values(path):
    matches = (ASSIGNMENT.match(line) for line in text(path).splitlines())
    return {match[1]: unquoted(match[2]) for match in matches if match}


def assignment(name, value):
    if "\n" in value or "\r" in value:
        raise ValueError(f"{name} has more than one line")
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"{name}='{escaped}'\n"


def write(path, wanted):
    kept = []
    for line in text(path).splitlines(keepends=True):
        match = ASSIGNMENT.match(line)
        if not (match and match[1] in wanted):
            kept.append(line if line.endswith("\n") else line + "\n")
    added = [assignment(name, wanted[name]) for name in sorted(wanted)]
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=".env.")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write("".join(kept + added))
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


def shared_home(path):
    return path.parent.parent if path.parent.name == "profiles" else path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", default=os.environ.get("HERMES_HOME"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    if not args.home:
        parser.error("set HERMES_HOME or pass --home")
    home = shared_home(Path(args.home).resolve())
    if not (home / "config.yaml").is_file():
        parser.error(f"no config.yaml in {home}")

    source = values(home / ".env")
    source.update({name: value for name, value in os.environ.items() if value})
    unknown, stale = set(), False
    for profile in [home, *sorted((home / "profiles").glob("[!.]*/"))]:
        needed = referenced(home / "config.yaml", profile / "config.yaml")
        current = values(profile / ".env")
        known = {name: source[name] for name in needed if source.get(name)}
        unknown |= {name for name in needed - known.keys() if not current.get(name)}
        wrong = {name: v for name, v in known.items() if current.get(name) != v}
        label = "default" if profile == home else profile.name
        if not wrong:
            print(f"{label}: ok")
            continue
        for name in sorted(wrong):
            print(f"{label}: {name} {'differs' if current.get(name) else 'missing'}")
        if args.apply:
            write(profile / ".env", wrong)
            print(f"{label}: written")
        else:
            stale = True
    for name in sorted(unknown):
        print(f"no value found for {name}", file=sys.stderr)
    return 1 if stale or unknown else 0


if __name__ == "__main__":
    sys.exit(main())
