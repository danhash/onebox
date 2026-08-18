from __future__ import annotations

import argparse
import sys

from onebox.pipeline import dumps, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="onebox",
        description="Classify pasted text: math, URLs, colors, CIDR, tracking, Gravatar, METAR.",
    )
    parser.add_argument("text", nargs="?", help="Input text. Reads stdin if omitted.")
    parser.add_argument("-q", "--quiet", action="store_true", help="Print only the primary copy value.")
    args = parser.parse_args(argv)
    if args.text is not None:
        text = args.text
    else:
        text = sys.stdin.read()
    hits = run(text)
    if args.quiet:
        if not hits:
            return 1
        value = hits[0].copy or hits[0].summary
        sys.stdout.write(value + "\n")
        return 0
    sys.stdout.write(dumps(text) + "\n")
    return 0 if hits else 1


if __name__ == "__main__":
    raise SystemExit(main())
