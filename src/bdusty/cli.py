"""The ``bdusty`` command line. Owner: T1 (frozen).

Top-level commands come from ``bdusty.commands.<name>`` modules (fixed list
below) and from ``bdusty.plugins`` entry points (``bdusty cam``, ``bdusty hubd``
...). Each module exposes ``register(subparsers)``; see docs/design/interfaces.md.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import sys

from . import __version__
from .plugins import load_plugins

# Order here is the order in `bdusty --help`.
COMMANDS = ("setup", "doctor", "boards", "guide", "radio", "station", "hub", "watch", "sim", "add")

DESCRIPTION = """\
bdusty links MeshCore LoRa meshes over the Internet: pick and flash radios,
run a base station, and bridge one channel with other meshes through a hub.

Start with `bdusty setup`, or try it without hardware: `bdusty sim demo`."""


def build_parser(plugins: bool = True) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bdusty", description=DESCRIPTION,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"bdusty {__version__}")
    p.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    sub = p.add_subparsers(title="commands", metavar="<command>", dest="command")
    for name in COMMANDS:
        importlib.import_module(f"bdusty.commands.{name}").register(sub)
    if plugins:
        load_plugins(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 0
    try:
        rc = func(args)
    except KeyboardInterrupt:
        return 130
    return 0 if rc is None else int(rc)


if __name__ == "__main__":
    sys.exit(main())
