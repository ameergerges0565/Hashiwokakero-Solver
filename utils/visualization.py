"""Text rendering for puzzles and completed bridge networks."""

from __future__ import annotations

from puzzle.puzzle import Puzzle

HORIZONTAL = {1: "─", 2: "═"}
VERTICAL = {1: "│", 2: "║"}


def render_ascii(puzzle: Puzzle) -> str:
    """Render the puzzle grid as plain text (islands shown by their clues).

    Active bridges are drawn between the islands: ``─``/``│`` for one bridge
    and ``═``/``║`` for a double bridge.  Crossings are impossible in a solved
    board, so overwriting a cell cannot hide a legal bridge.
    """
    grid = [
        [
            str(cell.required_bridges) if cell is not None else "."
            for cell in row
        ]
        for row in puzzle.grid
    ]

    for bridge in puzzle.bridges:
        first, second = bridge.island1, bridge.island2
        if first.row == second.row:
            symbol = HORIZONTAL[bridge.count]
            for col in range(min(first.col, second.col) + 1, max(first.col, second.col)):
                grid[first.row][col] = symbol
        else:
            symbol = VERTICAL[bridge.count]
            for row in range(min(first.row, second.row) + 1, max(first.row, second.row)):
                grid[row][first.col] = symbol

    return "\n".join(" ".join(row) for row in grid)


def bridge_summary(puzzle: Puzzle) -> str:
    """List the placed bridges in a compact readable form."""
    if not puzzle.bridges:
        return "No bridges placed."
    lines = []
    for bridge in puzzle.bridges:
        kind = "single" if bridge.count == 1 else "double"
        lines.append(
            f"  Island {bridge.island1.id} <{'-' * bridge.count}> "
            f"Island {bridge.island2.id}  ({kind})"
        )
    return "\n".join(lines)


def render_solution(puzzle: Puzzle, report: dict | None = None) -> str:
    """Render the final board together with an optional solver report."""
    parts = [render_ascii(puzzle), "", "Bridges:", bridge_summary(puzzle)]
    if report is not None:
        parts.extend([
            "",
            f"Algorithm : {report.get('algorithm', 'unknown')}",
            f"Solved    : {report.get('solved', False)}",
            f"Steps     : {report.get('generations', 0)}",
            f"Fitness   : {report.get('fitness', 0):.6f}",
            f"Degree err: {report.get('degree_error', 'n/a')}",
            f"Crossings : {report.get('crossings', 'n/a')}",
            f"Components: {report.get('components', 'n/a')}",
        ])
    return "\n".join(parts)


render_grid = render_ascii
