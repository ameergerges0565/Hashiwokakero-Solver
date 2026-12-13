"""Interactive command-line interface for the Hashiwokakero solver.

The interface covers the 'User Selection & Visualisation' requirement: the
user chooses grid dimensions and island clues (or a built-in puzzle), selects
one of the three algorithms, and watches progress while the puzzle is solved.
"""

from __future__ import annotations

import sys
from typing import Any, Callable, TextIO

from algorithms import ALGORITHMS, solve_puzzle
from puzzle.puzzle import Puzzle
from utils.visualization import render_ascii, render_solution

EXAMPLE_PUZZLES: dict[str, str] = {
    "square": "2.2\n...\n2.2",
    "uneven": "2...3\n.....\n1...2",
    "large": "2.2.2\n.....\n.....\n.....\n2.2.2",
}

ProgressCallback = Callable[[int, dict[str, Any]], None]


def choose_algorithm() -> str:
    """Prompt the user to pick one of the available solvers."""
    print("Available solvers:")
    for index, name in enumerate(ALGORITHMS, start=1):
        print(f"  {index}. {name}")

    while True:
        try:
            choice = input(f"Choose [1-{len(ALGORITHMS)}]: ").strip()
        except (EOFError, KeyboardInterrupt):
            raise
        if choice.isdigit() and 1 <= int(choice) <= len(ALGORITHMS):
            return ALGORITHMS[int(choice) - 1]
        print("Invalid choice, try again.")


def read_int(prompt: str, minimum: int, maximum: int, default: int | None = None) -> int:
    """Read an integer in ``[minimum, maximum]``; blank input returns default."""
    while True:
        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            raise
        if not raw and default is not None:
            return default
        if raw.lstrip("+-").isdigit():
            value = int(raw)
            if minimum <= value <= maximum:
                return value
        print(f"Please enter a number between {minimum} and {maximum}.")


def read_grid_size() -> tuple[int, int]:
    """Ask for the grid dimensions."""
    rows = read_int("Number of rows (1-20): ", 1, 20)
    cols = read_int("Number of columns (1-20): ", 1, 20)
    return rows, cols


def read_puzzle(rows: int, cols: int) -> Puzzle:
    """Read one line per row: digits for islands, '.' for empty cells."""
    print(
        f"\nEnter {rows} row(s) of {cols} character(s). "
        "Use a digit for an island clue and '.' for an empty cell "
        "(spaces are ignored; short rows are padded with '.')."
    )
    puzzle = Puzzle(rows, cols)
    island_id = 0
    for row in range(rows):
        while True:
            try:
                line = input(f"  Row {row + 1}/{rows}: ").strip().replace(" ", "")
            except (EOFError, KeyboardInterrupt):
                raise
            if len(line) > cols:
                print(f"  Too long: expected at most {cols} characters.")
                continue
            if any(char not in ".0123456789" for char in line):
                print("  Only digits (0-9) and '.' are allowed.")
                continue
            line = line.ljust(cols, ".")
            for col, char in enumerate(line):
                if char.isdigit():
                    puzzle.add_island(island_id, row, col, int(char))
                    island_id += 1
            break
    return puzzle


def choose_puzzle() -> Puzzle | None:
    """Let the user build a puzzle manually or load a built-in example."""
    print("\n=== Puzzle selection ===")
    print("  1. Enter grid dimensions and island values")
    for index, name in enumerate(EXAMPLE_PUZZLES, start=2):
        print(f"  {index}. Example: {name}")
    print("  0. Quit")

    choice = read_int("Choose: ", 0, len(EXAMPLE_PUZZLES) + 1)
    if choice == 0:
        return None
    if choice == 1:
        rows, cols = read_grid_size()
        return read_puzzle(rows, cols)
    name = list(EXAMPLE_PUZZLES)[choice - 2]
    return Puzzle.from_string(EXAMPLE_PUZZLES[name])


def read_search_settings(algorithm: str) -> dict[str, Any]:
    """Allow the user to tune the evolutionary search (blank = default)."""
    if algorithm == "backtracking":
        return {}
    print("\n=== Search settings (press Enter for defaults) ===")
    population = read_int("Population size [100]: ", 2, 1000, default=100)
    generations = read_int("Generations [300]: ", 1, 10000, default=300)
    return {"population_size": population, "generations": generations}


def make_progress_callback(interval: int = 25, stream: TextIO | None = None) -> ProgressCallback:
    """Build a callback that prints periodic progress so the user can watch."""
    output = stream if stream is not None else sys.stdout
    count = {"value": 0}

    def callback(step: int, info: dict[str, Any]) -> None:
        count["value"] += 1
        if count["value"] % interval != 0 and not info.get("solved"):
            return
        print(
            f"  [{info.get('algorithm', 'solver')}] step {step:>5} | "
            f"fitness={info.get('fitness', 0):.5f} | "
            f"degree error={info.get('degree_error', 'n/a')} | "
            f"crossings={info.get('crossings', 'n/a')} | "
            f"components={info.get('components', 'n/a')}",
            file=output,
        )

    return callback


def display_result(puzzle: Puzzle, report: dict[str, Any]) -> None:
    """Print the solved board, the bridges and the solver statistics."""
    print("\n=== Result ===")
    print(render_solution(puzzle, report))
    if report["solved"] and not puzzle.is_solved():
        print("\nWarning: the reported solution failed the independent validation.")


def run() -> None:
    """Run the interactive solver session."""
    print("=" * 60)
    print(" Hashiwokakero (Bridges) Solver")
    print(" Backtracking | Genetic Algorithm | Memetic Algorithm")
    print("=" * 60)

    try:
        while True:
            puzzle = choose_puzzle()
            if puzzle is None:
                print("Goodbye!")
                break

            while True:
                puzzle.reset_puzzle()
                print("\n=== Puzzle ===")
                print(render_ascii(puzzle))
                algorithm = choose_algorithm()
                settings = read_search_settings(algorithm)
                print(f"\nSolving with {algorithm} ...")
                report = solve_puzzle(
                    puzzle,
                    algorithm=algorithm,
                    progress_callback=make_progress_callback(),
                    **settings,
                )
                display_result(puzzle, report)

                again = input("\nTry another algorithm on this puzzle? [y/N]: ").strip().lower()
                if again not in ("y", "yes"):
                    break
    except (EOFError, KeyboardInterrupt):
        print("\nSession ended.")


main = run
