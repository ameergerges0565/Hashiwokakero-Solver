"""Solver implementations (backtracking, genetic, memetic) with one dispatch API."""

from __future__ import annotations

from typing import Any, Callable, Optional

from graph import graph_utils as gx
from puzzle.puzzle import Puzzle

from .backtracking import backtracking
from .genetic_algorithm import genetic_algorithm, solve_genetic_algorithm
from .memetic_algorithm import local_improve, solve as solve_memetic, solve_memetic as solve_memetic_alias

ALGORITHMS = ("backtracking", "genetic", "memetic")
ProgressCallback = Optional[Callable[[int, dict[str, Any]], None]]


def _configuration(puzzle: Puzzle) -> tuple[list, list[int]]:
    """Translate the puzzle's current bridges into a chromosome."""
    connections = list(puzzle.find_possible_connections())
    chromosome = []
    for u, v in connections:
        bridge = puzzle.get_bridge_between(u, v)
        chromosome.append(bridge.count if bridge else 0)
    return connections, chromosome


def _report(
    puzzle: Puzzle,
    algorithm: str,
    solved: bool,
    generations: int,
    message: str,
) -> dict[str, Any]:
    connections, chromosome = _configuration(puzzle)
    evaluation = gx.evaluate(puzzle, connections, chromosome)
    return {
        "solved": solved,
        "algorithm": algorithm,
        "generations": generations,
        "fitness": evaluation.fitness,
        "degree_error": evaluation.degree_error,
        "crossings": evaluation.crossings,
        "components": evaluation.components,
        "bridges": [
            (bridge.island1.id, bridge.island2.id, bridge.count)
            for bridge in puzzle.bridges
        ],
        "message": message,
    }


def solve_puzzle(
    puzzle: Puzzle,
    algorithm: str = "memetic",
    progress_callback: ProgressCallback = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Solve ``puzzle`` with the chosen algorithm and return a uniform report.

    All solvers mutate ``puzzle`` into the solved state on success.  The report
    always contains ``solved``, ``algorithm``, ``generations``, ``bridges`` and
    the fitness/constraint details so the UI can display them uniformly.
    """
    if algorithm not in ALGORITHMS:
        raise ValueError(
            f"Unknown algorithm {algorithm!r}; choose one of {', '.join(ALGORITHMS)}."
        )

    if algorithm == "backtracking":
        state = {"steps": 0}

        def wrapped(step: int, info: dict[str, Any]) -> None:
            state["steps"] = step
            if progress_callback is not None:
                progress_callback(step, info)

        kwargs.pop("generations", None)
        solved = backtracking(puzzle, progress_callback=wrapped)
        return _report(
            puzzle, algorithm, solved, state["steps"],
            "Solved by systematic backtracking." if solved
            else "No solution exists for this puzzle.",
        )

    if algorithm == "genetic":
        generations = kwargs.pop("generations", 500)
        solved = genetic_algorithm(
            puzzle, generations=generations,
            progress_callback=progress_callback, **kwargs
        )
        return _report(
            puzzle, algorithm, solved, generations,
            "Solved by the genetic algorithm." if solved
            else "No valid solution found by the genetic algorithm.",
        )

    return solve_memetic(
        puzzle, progress_callback=progress_callback, **kwargs
    )


__all__ = [
    "ALGORITHMS",
    "backtracking",
    "genetic_algorithm",
    "solve_genetic_algorithm",
    "solve_memetic",
    "solve_memetic_alias",
    "local_improve",
    "solve_puzzle",
]
