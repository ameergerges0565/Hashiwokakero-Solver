"""Tests for the genetic algorithm solver."""

import pytest

from puzzle.puzzle import Puzzle
from algorithms.genetic_algorithm import genetic_algorithm

SQUARE = "2.2\n...\n2.2"


def test_returns_valid_solution() -> None:
    puzzle = Puzzle.from_string(SQUARE)

    assert genetic_algorithm(
        puzzle, population_size=40, generations=200, seed=7
    )
    assert puzzle.is_solved()


def test_progress_callback_is_invoked() -> None:
    # This puzzle cannot be satisfied (four degree-1 islands cannot form one
    # network), so the GA must run every generation and report its progress.
    puzzle = Puzzle.from_string("1.1\n...\n1.1")
    seen: list[int] = []

    assert not genetic_algorithm(
        puzzle,
        population_size=30,
        generations=5,
        seed=1,
        progress_callback=lambda step, info: seen.append(step),
    )
    assert seen == [1, 2, 3, 4, 5]


def test_rejects_invalid_parameters() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    with pytest.raises(ValueError):
        genetic_algorithm(puzzle, population_size=1)
    with pytest.raises(ValueError):
        genetic_algorithm(puzzle, generations=0)
