"""Entry point for the Hashiwokakero solver (terminal UI or GUI)."""

import argparse

from puzzle import Puzzle
from ui.interface import run


def create_example_puzzle() -> Puzzle:
    """Return a small, solvable puzzle useful for demos and manual checks."""
    return Puzzle.from_string("2.2\n...\n2.2")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hashiwokakero solver")
    parser.add_argument(
        "--gui", action="store_true",
        help="launch the graphical (Tkinter) interface instead of the terminal UI",
    )
    args = parser.parse_args()

    if args.gui:
        from ui import launch_gui

        launch_gui()
    else:
        run()


if __name__ == "__main__":
    main()
