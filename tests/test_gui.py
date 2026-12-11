"""Tests for the Tkinter GUI helpers and a window smoke test."""

import os

import pytest

from puzzle.puzzle import Puzzle
from ui.gui import (
    HashiGUI,
    clone_with_bridges,
    configuration_puzzle,
    draw_puzzle,
    grid_from_values,
    values_from_puzzle,
)

SQUARE = "2.2\n...\n2.2"


def test_grid_from_values_builds_islands() -> None:
    puzzle = grid_from_values(3, 3, ["2", ".", "2", "", "", "", "2", ".", "2"])
    assert len(puzzle.islands) == 4
    assert puzzle.islands[0].clue == 2
    assert (puzzle.islands[1].row, puzzle.islands[1].col) == (0, 2)


def test_grid_from_values_accepts_multi_digit_clues() -> None:
    puzzle = grid_from_values(2, 2, ["10", ".", ".", "."])
    assert puzzle.islands[0].clue == 10


@pytest.mark.parametrize("values", [
    ["2"],
    ["x", ".", ".", "."],
    ["17", ".", ".", "."],
])
def test_grid_from_values_rejects_bad_input(values: list[str]) -> None:
    with pytest.raises(ValueError):
        grid_from_values(2, 2, values)


def test_values_from_puzzle_roundtrip() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    values = values_from_puzzle(puzzle)
    rebuilt = grid_from_values(puzzle.rows, puzzle.cols, values)
    assert [(i.row, i.col, i.clue) for i in rebuilt.islands] == [
        (i.row, i.col, i.clue) for i in puzzle.islands
    ]


def test_configuration_puzzle_matches_solved_state() -> None:
    original = Puzzle.from_string(SQUARE)
    connections = original.find_possible_connections()
    snapshot = configuration_puzzle(original, connections, [1] * len(connections))
    assert snapshot.is_solved()


def test_clone_with_bridges() -> None:
    original = Puzzle.from_string(SQUARE)
    snapshot = clone_with_bridges(original, [(0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 3, 1)])
    assert snapshot.is_solved()
    assert len(original.bridges) == 0  # original untouched


@pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="No display available")
def test_gui_window_smoke(monkeypatch: pytest.MonkeyPatch) -> None:
    import tkinter as tk

    monkeypatch.setattr("ui.gui.messagebox.showinfo", lambda *a, **k: None)
    root = tk.Tk()
    try:
        app = HashiGUI(root)
        assert len(app._read_entries()) == 9
        assert app._read_entries()[0] == "2"

        app._build_grid_from_spinboxes()
        assert all(value == "" for value in app._read_entries())
        draw_puzzle(app.canvas, Puzzle.from_string(SQUARE))

        app._load_example()
        app.algorithm_var.set("backtracking")
        app._start_solve()
        for _ in range(500):
            root.update()
            app._poll_queue()
            if not app.solving:
                break
        assert not app.solving
        assert app.status_var.get() == "Solved."
    finally:
        root.destroy()
