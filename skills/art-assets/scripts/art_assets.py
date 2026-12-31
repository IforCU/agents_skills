"""Turn images from a subscription image AI into 2D assets: cutouts, frames, pixel art, tiles, and maps.

Every command prints one JSON line. Exit status: 0 done (read the warnings), 1 failed, 2 wrong usage.
Output goes to a new folder; nothing is ever replaced.
"""
from __future__ import annotations

import argparse
import importlib
import sys
import traceback

sys.dont_write_bytecode = True  # keep caches out of the skill folder, which installers copy and compare

if sys.version_info < (3, 11):
    sys.exit("art_assets.py needs Python 3.11 or later")

try:
    import common
except ModuleNotFoundError as exc:
    sys.exit(f"missing Python package: {exc.name} (this skill needs numpy, Pillow, and scipy)")

MODULES = ("imaging", "mapping", "routes")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="art_assets.py", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in MODULES:
        importlib.import_module(name).add_commands(commands)
    return parser


def main(argv=None) -> int:
    try:
        parser = build_parser()
    except ModuleNotFoundError as exc:
        common.emit({"status": "error", "code": "MISSING_PACKAGE",
                     "message": f"missing Python package: {exc.name} (this skill needs numpy, Pillow, and scipy)"})
        return 1
    args = parser.parse_args(argv)
    try:
        common.emit(args.run(args))
        return 0
    except common.ArtError as exc:
        error = exc
    except OSError as exc:
        error = common.ArtError("FILE_ERROR", f"a file or folder could not be used: {exc}")
    except Exception as exc:  # callers read one JSON line, whatever happens; the trace goes to standard error
        common.note(traceback.format_exc())
        error = common.ArtError("INTERNAL_ERROR", f"a fault in this script: {type(exc).__name__}: {exc}")
    common.note(f"error: {error.code}: {error}")
    common.emit({**error.info, "status": "error", "code": error.code, "message": str(error)})
    return 1


if __name__ == "__main__":
    sys.exit(main())
