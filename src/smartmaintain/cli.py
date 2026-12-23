"""Command line entry points shared by DVC, CI and the live demonstration."""

import argparse

from .data import fetch, prepare


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["fetch", "prepare", "fit", "register", "monitor"])
    parser.add_argument(
        "--scenario", choices=["normal", "temperature", "concept"], default="temperature"
    )
    args = parser.parse_args()
    if args.action == "monitor":
        from .monitor import monitor

        monitor(args.scenario)
    elif args.action in ("fit", "register"):
        from .training import fit, register

        {"fit": fit, "register": register}[args.action]()
    else:
        {"fetch": fetch, "prepare": prepare}[args.action]()


if __name__ == "__main__":
    main()
