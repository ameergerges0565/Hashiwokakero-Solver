"""Tests for graph utilities."""

import pytest

from puzzle.puzzle import Puzzle
from graph.graph_utils import (
    Bridge,
    candidate_bridges,
    component_count,
    edge_crosses,
    evaluate,
    has_crossing,
    island_map,
    is_connected,
    isolated_subnetworks,
)


SQUARE = "2.2\n...\n2.2"


def test_candidate_bridges_are_aligned() -> None:
    puzzle = Puzzle.from_string("1.1\n...\n1.1")
    bridges = candidate_bridges(puzzle)

    assert Bridge(0, 1) in bridges
    assert Bridge(0, 2) in bridges
    assert all(
        puzzle.islands[b.a].row == puzzle.islands[b.b].row
        or puzzle.islands[b.a].col == puzzle.islands[b.b].col
        for b in bridges
    )


def test_candidate_bridges_ignore_blocked_islands() -> None:
    puzzle = Puzzle.from_string("1.1.1")
    bridges = candidate_bridges(puzzle)
    assert Bridge(0, 1) in bridges
    assert Bridge(1, 2) in bridges
    assert Bridge(0, 2) not in bridges


def test_is_connected_with_full_bridge_set() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    ring = [Bridge(0, 1), Bridge(0, 2), Bridge(1, 3), Bridge(2, 3)]
    assert is_connected(puzzle, ring)
    assert not is_connected(puzzle, ring[:2])


def test_edge_crosses_detects_only_interior_crossings() -> None:
    # Bottom horizontal (3, 4) crosses the interior vertical (2, 5) at (2, 2).
    puzzle = Puzzle.from_string("1...1\n..1..\n1...1\n..1..")
    lookup = island_map(puzzle)

    assert edge_crosses(puzzle, (3, 4), (2, 5), lookup)
    assert edge_crosses(puzzle, (2, 5), (3, 4), lookup)  # symmetric
    assert not edge_crosses(puzzle, (0, 1), (2, 5), lookup)  # no row overlap
    assert not edge_crosses(puzzle, (0, 1), (0, 3), lookup)  # shared island


def test_evaluate_marks_solved_square_valid() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    connections = puzzle.find_possible_connections()
    solution = [1, 1, 1, 1]
    result = evaluate(puzzle, connections, solution)

    assert result.valid
    assert result.degree_error == 0
    assert result.crossings == 0
    assert result.components == 1
    assert result.fitness == 1.0


def test_isolated_subnetworks_detected() -> None:
    puzzle = Puzzle.from_string(SQUARE)
    connections = puzzle.find_possible_connections()
    broken = [1, 0, 0, 1]  # two islands connected, the other two isolated

    assert has_crossing(puzzle, connections) is False
    assert component_count(puzzle, connections, broken) == 2
    assert len(isolated_subnetworks(puzzle, connections, broken)) == 2
    assert not evaluate(puzzle, connections, broken).valid


def test_crossing_configuration_is_invalid() -> None:
    puzzle = Puzzle.from_string("1...1\n..1..\n1...1\n..1..")
    connections = puzzle.find_possible_connections()
    chromosome = [1] * len(connections)
    result = evaluate(puzzle, connections, chromosome)
    assert result.crossings >= 1
    assert not result.valid
