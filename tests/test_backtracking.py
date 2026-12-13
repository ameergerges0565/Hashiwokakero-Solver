"""Tests for the backtracking solver."""

from puzzle.puzzle import Puzzle
from algorithms.backtracking import backtracking

SQUARE = "2.2\n...\n2.2"


def test_solves_small_puzzle() -> None:
    puzzle = Puzzle.from_string(SQUARE)

    assert backtracking(puzzle)
    assert puzzle.is_solved()
    assert len(puzzle.bridges) == 4


def test_rejects_puzzle_with_odd_clue_sum() -> None:
    puzzle = Puzzle.from_string("1")

    assert not backtracking(puzzle)
    assert not puzzle.bridges


def test_reports_progress() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    steps: list[int] = []

    assert backtracking(
        puzzle,
        progress_callback=lambda step, info: steps.append(step),
    )
    assert steps == list(range(1, len(steps) + 1))
    assert steps
