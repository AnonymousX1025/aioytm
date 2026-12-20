import re
import sys
from pathlib import Path

INIT = Path(__file__).resolve().parent.parent / "aioytm" / "__init__.py"


def main() -> int:
    match = re.search(r'^__version__ = "([^"]+)"$', INIT.read_text(encoding="utf-8"), re.MULTILINE)

    if match is None:
        print(f"No __version__ found in {INIT}", file=sys.stderr)
        return 1

    print(match.group(1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
