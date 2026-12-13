"""Tests for the interactive UI and the unified solver dispatcher."""

import pytest

from algorithms import ALGORITHMS, solve_puzzle
from puzzle.puzzle import Puzzle
from ui.interface import (
    EXAMPLE_PUZZLES,
    choose_algorithm,
    display_result,
    make_progress_callback,
    read_puzzle,
)
from utils.visualization import render_ascii, render_solution

SQUARE = "2.2\n...\n2.2"


def test_read_puzzle_from_grid_lines(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = iter(["2 . 2", "...", "2.2"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))

    puzzle = read_puzzle(3, 3)
    assert len(puzzle.islands) == 4
    assert puzzle.islands[0].clue == 2
    assert (puzzle.islands[1].row, puzzle.islands[1].col) == (0, 2)


def test_choose_algorithm_retries_on_invalid_input(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers = iter(["9", "2"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))

    assert choose_algorithm() == "genetic"


def test_progress_callback_is_throttled(capsys: pytest.CaptureFixture[str]) -> None:
    callback = make_progress_callback(interval=2)
    info = {"algorithm": "memetic", "fitness": 0.5}
    callback(1, info)
    callback(2, info)
    out = capsys.readouterr().out
    assert "step     2" in out
    assert "step     1" not in out


def test_render_solution_shows_bridges() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    assert solve_puzzle(puzzle, "backtracking")["solved"]

    rendered = render_solution(puzzle, {"algorithm": "backtracking", "solved": True})
    assert "Bridges:" in rendered
    assert "═" in rendered or "─" in rendered


def test_display_result(capsys: pytest.CaptureFixture[str]) -> None:
    puzzle = Puzzle.from_string(SQUARE)
    report = solve_puzzle(puzzle, "backtracking")

    display_result(puzzle, report)
    out = capsys.readouterr().out
    assert "Algorithm : backtracking" in out
    assert "Solved    : True" in out


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_dispatcher_returns_uniform_report(algorithm: str) -> None:
    puzzle = Puzzle.from_string(SQUARE)
    settings = {"population_size": 30, "generations": 100, "seed": 3}

    report = solve_puzzle(puzzle, algorithm, **settings)
    assert set(report) >= {
        "solved", "algorithm", "generations", "fitness",
        "degree_error", "crossings", "components", "bridges", "message",
    }
    assert report["algorithm"] == algorithm
    assert report["solved"] is True
    assert puzzle.is_solved()


@pytest.mark.parametrize("name", list(EXAMPLE_PUZZLES))
def test_built_in_examples_are_solvable(name: str) -> None:
    puzzle = Puzzle.from_string(EXAMPLE_PUZZLES[name])

    assert solve_puzzle(puzzle, "backtracking")["solved"]
    assert puzzle.is_solved()


def test_dispatcher_rejects_unknown_algorithm() -> None:
    with pytest.raises(ValueError):
        solve_puzzle(Puzzle.from_string(SQUARE), "unknown")
