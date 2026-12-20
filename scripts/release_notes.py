import re
import sys
from pathlib import Path


def section(changelog: str, version: str) -> str | None:
    heading = re.compile(rf"^## \[{re.escape(version)}\][^\n]*\n", re.MULTILINE)
    match = heading.search(changelog)

    if match is None:
        return None

    # The section ends at the next release heading or the link references.
    end = re.compile(r"^(## \[|\[[^\]]+\]: )", re.MULTILINE).search(changelog, match.end())
    body = changelog[match.end() : end.start() if end else len(changelog)]

    return body.strip() or None


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(__doc__.strip(), file=sys.stderr)
        return 2

    version = sys.argv[1].removeprefix("v")
    path = Path(sys.argv[2] if len(sys.argv) == 3 else "CHANGELOG.md")
    notes = section(path.read_text(encoding="utf-8"), version)

    if notes is None:
        print(f"{path} has no '## [{version}]' section with content", file=sys.stderr)
        return 1

    print(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
