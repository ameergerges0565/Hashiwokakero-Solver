"""Graph-theoretic utilities for Hashiwokakero bridge configurations.

A Hashi board is naturally a graph: islands are vertices and legal
horizontal/vertical lines of sight are candidate edges.  This module holds the
small graph primitives shared by every solver:

* candidate-edge generation,
* geometric bridge-crossing detection,
* degree bookkeeping,
* connected-component analysis (isolated sub-networks), and
* a single fitness evaluation that combines all constraint violations.

Keeping these checks in one place means the backtracking, genetic and memetic
solvers all agree on what a "valid" bridge configuration is, and the
evolutionary fitness evaluation can test crossings and sub-networks rapidly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Sequence

if TYPE_CHECKING:  # avoids a circular import with ``puzzle.puzzle``
    from puzzle.puzzle import Puzzle


Edge = tuple[Any, Any]
"""A candidate bridge stored as a pair of island *ids*."""


@dataclass(frozen=True)
class Bridge:
    """A candidate bridge expressed as 0-based indices into ``puzzle.islands``."""

    a: int
    b: int

    def ids(self, puzzle: Puzzle) -> Edge:
        """Return the island ids represented by this index-based bridge."""
        return (puzzle.islands[self.a].id, puzzle.islands[self.b].id)


# ---------------------------------------------------------------------------
# Candidate edges
# ---------------------------------------------------------------------------


def candidate_bridges(puzzle: Puzzle) -> list[Bridge]:
    """List island pairs aligned horizontally/vertically with no island between."""
    islands = puzzle.islands
    candidates: list[Bridge] = []

    for i, first in enumerate(islands):
        for j in range(i + 1, len(islands)):
            second = islands[j]
            same_row = first.row == second.row
            same_col = first.col == second.col
            if not (same_row or same_col):
                continue

            if same_row:
                lo, hi = sorted((first.col, second.col))
                blocked = any(
                    island.row == first.row and lo < island.col < hi
                    for island in islands
                )
            else:
                lo, hi = sorted((first.row, second.row))
                blocked = any(
                    island.col == first.col and lo < island.row < hi
                    for island in islands
                )

            if not blocked:
                candidates.append(Bridge(i, j))

    return candidates


def candidate_edges(puzzle: Puzzle) -> list[Edge]:
    """Same as :func:`candidate_bridges` but expressed with island ids."""
    return [bridge.ids(puzzle) for bridge in candidate_bridges(puzzle)]


def island_map(puzzle: Puzzle) -> dict[Any, Any]:
    """Map every island id to its island object."""
    return {island.id: island for island in puzzle.islands}


def active_edges(
    connections: Sequence[Edge], chromosome: Sequence[int]
) -> list[Edge]:
    """Return the edges whose gene has at least one bridge."""
    return [
        edge for count, edge in zip(chromosome, connections) if count > 0
    ]


# ---------------------------------------------------------------------------
# Crossing detection
# ---------------------------------------------------------------------------


def edge_crosses(
    puzzle: Puzzle,
    edge1: Edge,
    edge2: Edge,
    islands: dict[Any, Any] | None = None,
) -> bool:
    """Return ``True`` if two straight bridges cross at a non-endpoint point.

    Bridges sharing an island are never considered crossings, and parallel
    (collinear) edges cannot cross.  ``islands`` may be supplied by callers that
    already built the id -> island lookup, avoiding repeated work in fitness
    evaluation.
    """
    lookup = islands if islands is not None else island_map(puzzle)
    try:
        a, b = lookup[edge1[0]], lookup[edge1[1]]
        c, d = lookup[edge2[0]], lookup[edge2[1]]
    except KeyError:
        return False

    # Bridges that share an endpoint meet legally at an island.
    if {a.id, b.id} & {c.id, d.id}:
        return False

    # Parallel edges don't cross (collinear overlap is impossible between
    # candidates because an island would sit between the two endpoints).
    horizontal1 = a.row == b.row
    horizontal2 = c.row == d.row
    if horizontal1 == horizontal2:
        return False

    if horizontal1:
        return (
            min(a.col, b.col) < c.col < max(a.col, b.col)
            and min(c.row, d.row) < a.row < max(c.row, d.row)
        )
    return (
        min(c.col, d.col) < a.col < max(c.col, d.col)
        and min(a.row, b.row) < c.row < max(a.row, b.row)
    )


def crossing_pairs(
    puzzle: Puzzle,
    edges: Sequence[Edge],
    islands: dict[Any, Any] | None = None,
) -> list[tuple[int, int]]:
    """Return index pairs of edges in ``edges`` that cross each other."""
    lookup = islands if islands is not None else island_map(puzzle)
    crossings: list[tuple[int, int]] = []
    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            if edge_crosses(puzzle, edges[i], edges[j], lookup):
                crossings.append((i, j))
    return crossings


def crossing_indices(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
    islands: dict[Any, Any] | None = None,
) -> list[tuple[int, int]]:
    """Return indices of crossing *active* genes relative to ``connections``."""
    lookup = islands if islands is not None else island_map(puzzle)
    active = [i for i, count in enumerate(chromosome) if count > 0]
    crossings: list[tuple[int, int]] = []
    for pos, i in enumerate(active):
        for j in active[pos + 1 :]:
            if edge_crosses(puzzle, connections[i], connections[j], lookup):
                crossings.append((i, j))
    return crossings


def has_crossing(
    puzzle: Puzzle,
    edges: Sequence[Edge],
    islands: dict[Any, Any] | None = None,
) -> bool:
    """Rapid boolean test used when only the existence of a crossing matters."""
    lookup = islands if islands is not None else island_map(puzzle)
    for i in range(len(edges)):
        for j in range(i + 1, len(edges)):
            if edge_crosses(puzzle, edges[i], edges[j], lookup):
                return True
    return False


# ---------------------------------------------------------------------------
# Degrees and connectivity
# ---------------------------------------------------------------------------


def degrees(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
) -> dict[Any, int]:
    """Count the bridges incident to every island."""
    degree = {island.id: 0 for island in puzzle.islands}
    for count, (u, v) in zip(chromosome, connections):
        degree[u] += count
        degree[v] += count
    return degree


def connected_components(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
) -> list[list[Any]]:
    """Partition the islands into connected components using active bridges."""
    adjacency: dict[Any, list[Any]] = {island.id: [] for island in puzzle.islands}
    for count, (u, v) in zip(chromosome, connections):
        if count > 0:
            adjacency[u].append(v)
            adjacency[v].append(u)

    seen: set[Any] = set()
    components: list[list[Any]] = []
    for island in puzzle.islands:
        if island.id in seen:
            continue
        component: list[Any] = []
        stack = [island.id]
        seen.add(island.id)
        while stack:
            node = stack.pop()
            component.append(node)
            for neighbour in adjacency[node]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    stack.append(neighbour)
        components.append(component)
    return components


def component_count(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
) -> int:
    """Number of connected components (1 == a single network)."""
    return len(connected_components(puzzle, connections, chromosome))


def isolated_subnetworks(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
) -> list[list[Any]]:
    """Return the disconnected groups, or an empty list when fully connected."""
    components = connected_components(puzzle, connections, chromosome)
    return components if len(components) > 1 else []


def is_connected(puzzle: Puzzle, bridges: Sequence[Bridge]) -> bool:
    """Check whether the given index-based bridges form one network."""
    if not puzzle.islands:
        return True
    neighbours: dict[int, list[int]] = {i: [] for i in range(len(puzzle.islands))}
    for bridge in bridges:
        neighbours[bridge.a].append(bridge.b)
        neighbours[bridge.b].append(bridge.a)

    seen = {0}
    stack = [0]
    while stack:
        node = stack.pop()
        for neighbour in neighbours[node]:
            if neighbour not in seen:
                seen.add(neighbour)
                stack.append(neighbour)
    return len(seen) == len(puzzle.islands)


def configuration_is_connected(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
) -> bool:
    """Check connectivity for an id-based chromosome configuration."""
    return component_count(puzzle, connections, chromosome) <= 1


# ---------------------------------------------------------------------------
# Fitness evaluation
# ---------------------------------------------------------------------------


@dataclass
class Evaluation:
    """Constraint report for a chromosome."""

    fitness: float
    valid: bool
    degree_error: int
    crossings: int
    components: int
    degrees: dict[Any, int]


def evaluate(
    puzzle: Puzzle,
    connections: Sequence[Edge],
    chromosome: Sequence[int],
    islands: dict[Any, Any] | None = None,
) -> Evaluation:
    """Score a bridge configuration; higher fitness means fewer violations.

    The penalty weights (degree 10, crossing 8, extra component 3) reflect that
    unmet island clues are the hardest constraint, followed by crossings and
    finally disconnected sub-networks.  Only a configuration with no violations
    at all is marked valid.
    """
    lookup = islands if islands is not None else island_map(puzzle)
    degree = degrees(puzzle, connections, chromosome)
    degree_error = sum(
        abs(degree[island.id] - island.required_bridges)
        for island in puzzle.islands
    )
    crossing_count = len(crossing_indices(puzzle, connections, chromosome, lookup))
    components = component_count(puzzle, connections, chromosome)
    penalty = (
        10 * degree_error
        + 8 * crossing_count
        + 3 * max(0, components - 1)
    )
    valid = degree_error == 0 and crossing_count == 0 and components <= 1
    return Evaluation(
        fitness=1.0 / (1.0 + penalty),
        valid=valid,
        degree_error=degree_error,
        crossings=crossing_count,
        components=components,
        degrees=degree,
    )
