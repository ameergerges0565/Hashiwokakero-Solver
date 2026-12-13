"""Tests for the memetic solver."""

import random

import pytest

from puzzle.puzzle import Puzzle
from algorithms.memetic_algorithm import local_improve, solve, solve_memetic
from graph import graph_utils as gx

SQUARE = "2.2\n...\n2.2"
UNEVEN = "2...3\n.....\n1...2"


def test_returns_valid_solution() -> None:
    puzzle = Puzzle.from_string(SQUARE)

    report = solve(
        puzzle,
        population_size=30,
        generations=100,
        local_search_elites=3,
        seed=11,
    )

    assert report is not None
    assert report["solved"] is True
    assert report["algorithm"] == "memetic"
    assert report["bridges"]
    assert report["fitness"] == pytest.approx(1.0)
    assert puzzle.is_solved()


def test_alias_matches_solve() -> None:
    assert solve_memetic is solve


def test_progress_callback_reports_generations() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    seen: list[int] = []

    solve(
        puzzle,
        population_size=20,
        generations=3,
        local_search_elites=2,
        progress_callback=lambda step, info: seen.append(step),
    )
    # The solver may finish before the generation cap; whatever it reports is
    # a prefix of 1..generations.
    assert seen and seen == list(range(1, len(seen) + 1))


def test_local_search_reduces_constraint_violations() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    connections = puzzle.find_possible_connections()
    islands = gx.island_map(puzzle)
    broken = [1, 0, 1, 0]

    improved = local_improve(puzzle, broken, connections, islands, random.Random(3))
    assert gx.evaluate(puzzle, connections, improved).fitness >= gx.evaluate(
        puzzle, connections, broken
    ).fitness


def test_unsolvable_puzzle_is_reported() -> None:
    puzzle = Puzzle.from_string("1")

    report = solve(puzzle, population_size=10, generations=5)
    assert report is not None
    assert report["solved"] is False
    assert not puzzle.bridges


def test_uneven_puzzle_is_solved() -> None:
    puzzle = Puzzle.from_string(UNEVEN)

    report = solve(puzzle, population_size=40, generations=150, seed=5)
    assert report["solved"] is True
    assert puzzle.is_solved()
