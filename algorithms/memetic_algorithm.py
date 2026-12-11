"""Memetic solver: evolutionary search refined by problem-specific local search.

A memetic algorithm (MA) is a genetic algorithm whose individuals also undergo
individual learning.  Here every refined individual is improved with two local
moves described in the project specification:

* **swapping bridge directions** - move a bridge from one connection to another
  (preferably one incident to the same island), and
* **merging isolated sub-networks** - add a bridge between two currently
  disconnected components.

Both moves are accepted only when they do not create a crossing and when the
island capacities allow them; the graph utilities in :mod:`graph.graph_utils`
supply the degree, crossing and component checks used by the fitness function.
"""

from __future__ import annotations

import random
from typing import Any, Callable, Optional, Sequence

from puzzle.puzzle import Puzzle
from graph import graph_utils as gx
from algorithms.genetic_algorithm import (
    _apply_solution,
    _crossover,
    _mutate,
    _random_chromosome,
    _repair_chromosome,
    _tournament_selection,
)

Chromosome = list[int]
ProgressCallback = Optional[Callable[[int, dict[str, Any]], None]]


def _requirements(puzzle: Puzzle) -> dict[Any, int]:
    return {island.id: island.required_bridges for island in puzzle.islands}


def _can_add(
    chromosome: Sequence[int],
    connections: Sequence[tuple[Any, Any]],
    index: int,
    degree: dict[Any, int],
    requirements: dict[Any, int],
) -> bool:
    """Whether one more bridge may be placed on ``connections[index]``."""
    u, v = connections[index]
    return (
        chromosome[index] < 2
        and degree[u] < requirements[u]
        and degree[v] < requirements[v]
    )


def _merge_subnetworks(
    puzzle: Puzzle,
    chromosome: Chromosome,
    connections: Sequence[tuple[Any, Any]],
    islands: dict[Any, Any],
    requirements: dict[Any, int],
    rng: random.Random,
) -> Chromosome | None:
    """Add a bridge that joins two isolated sub-networks, if possible."""
    components = gx.connected_components(puzzle, connections, chromosome)
    if len(components) <= 1:
        return None

    component_of: dict[Any, int] = {}
    for number, component in enumerate(components):
        for island_id in component:
            component_of[island_id] = number

    degree = gx.degrees(puzzle, connections, chromosome)
    candidates = []
    for index, (u, v) in enumerate(connections):
        if component_of.get(u) == component_of.get(v):
            continue
        if not _can_add(chromosome, connections, index, degree, requirements):
            continue
        active = gx.active_edges(connections, chromosome) + [(u, v)]
        if gx.has_crossing(puzzle, active, islands):
            continue
        candidates.append(index)

    if not candidates:
        return None
    improved = list(chromosome)
    improved[rng.choice(candidates)] += 1
    return improved


def _swap_bridge_direction(
    puzzle: Puzzle,
    chromosome: Chromosome,
    connections: Sequence[tuple[Any, Any]],
    islands: dict[Any, Any],
    requirements: dict[Any, int],
    rng: random.Random,
) -> Chromosome | None:
    """Reassign one bridge from a connection to a different connection."""
    active = [i for i, count in enumerate(chromosome) if count > 0]
    if not active:
        return None

    source = rng.choice(active)
    u, v = connections[source]
    # Prefer connections incident to the same island: this is the literal
    # "swap bridge direction" move.  Other connections are a fallback.
    incident = [
        i
        for i, (a, b) in enumerate(connections)
        if i != source and (a in (u, v) or b in (u, v))
    ]
    others = [
        i for i in range(len(connections)) if i != source and i not in incident
    ]
    rng.shuffle(incident)
    rng.shuffle(others)

    for target in incident + others:
        improved = list(chromosome)
        improved[source] -= 1
        degree = gx.degrees(puzzle, connections, improved)
        if not _can_add(improved, connections, target, degree, requirements):
            continue
        a, b = connections[target]
        active_after = gx.active_edges(connections, improved) + [(a, b)]
        if gx.has_crossing(puzzle, active_after, islands):
            continue
        improved[target] += 1
        return improved
    return None


def local_improve(
    puzzle: Puzzle,
    chromosome: Chromosome,
    connections: Sequence[tuple[Any, Any]],
    islands: dict[Any, Any],
    rng: random.Random,
    iterations: int = 6,
) -> Chromosome:
    """Refine one individual with repeated local-search moves."""
    genes = _repair_chromosome(puzzle, list(chromosome), connections, islands, rng)
    current = gx.evaluate(puzzle, connections, genes, islands)
    requirements = _requirements(puzzle)

    for _ in range(iterations):
        if current.valid:
            break
        neighbours: list[Chromosome] = []
        merged = _merge_subnetworks(
            puzzle, genes, connections, islands, requirements, rng
        )
        if merged is not None:
            neighbours.append(merged)
        for _ in range(3):
            swapped = _swap_bridge_direction(
                puzzle, genes, connections, islands, requirements, rng
            )
            if swapped is not None and swapped not in neighbours:
                neighbours.append(swapped)
        if not neighbours:
            break

        best_genes, best_eval = genes, current
        for neighbour in neighbours:
            evaluation = gx.evaluate(puzzle, connections, neighbour, islands)
            if evaluation.fitness > best_eval.fitness:
                best_genes, best_eval = neighbour, evaluation
        if best_eval.fitness < current.fitness:
            break
        genes, current = best_genes, best_eval

    return genes


def _result(
    puzzle: Puzzle,
    solved: bool,
    algorithm: str,
    generations: int,
    evaluation: gx.Evaluation | None,
    message: str,
) -> dict[str, Any]:
    """Build the report returned to callers / the UI."""
    bridges = [
        (bridge.island1.id, bridge.island2.id, bridge.count)
        for bridge in puzzle.bridges
    ]
    return {
        "solved": solved,
        "algorithm": algorithm,
        "generations": generations,
        "fitness": evaluation.fitness if evaluation else 0.0,
        "degree_error": evaluation.degree_error if evaluation else None,
        "crossings": evaluation.crossings if evaluation else None,
        "components": evaluation.components if evaluation else None,
        "bridges": bridges,
        "message": message,
    }


def solve(
    puzzle: Puzzle,
    population_size: int = 100,
    generations: int = 500,
    crossover_rate: float = 0.8,
    mutation_rate: float = 0.05,
    elitism_count: int = 2,
    tournament_size: int = 3,
    local_search_iterations: int = 6,
    local_search_elites: int = 4,
    local_search_probability: float = 0.25,
    seed: Optional[int] = None,
    progress_callback: ProgressCallback = None,
    verbose: bool = False,
) -> dict | None:
    """Solve ``puzzle`` with a memetic algorithm, leaving the solution on it.

    The method returns a report dictionary even when no solution is found
    (``report['solved']`` is then ``False``).  ``progress_callback`` is invoked
    once per generation with ``(generation, info)`` so a UI can watch the
    search, exactly as required for the visualisation part of the project.
    """
    if population_size < 2:
        raise ValueError("population_size must be at least 2.")
    if generations < 1:
        raise ValueError("generations must be at least 1.")
    if not 0.0 <= crossover_rate <= 1.0:
        raise ValueError("crossover_rate must be between 0 and 1.")
    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate must be between 0 and 1.")
    if not 0 <= elitism_count < population_size:
        raise ValueError("elitism_count must be between 0 and population_size.")
    if tournament_size < 1:
        raise ValueError("tournament_size must be at least 1.")
    if local_search_iterations < 1:
        raise ValueError("local_search_iterations must be at least 1.")
    if not 0.0 <= local_search_probability <= 1.0:
        raise ValueError("local_search_probability must be between 0 and 1.")

    label = "memetic"
    if not puzzle.islands:
        return _result(puzzle, True, label, 0, None, "Puzzle has no islands.")
    total_required = sum(island.required_bridges for island in puzzle.islands)
    if total_required % 2 != 0:
        return _result(
            puzzle, False, label, 0, None,
            "Impossible puzzle: the sum of island clues is odd.",
        )

    connections = list(puzzle.find_possible_connections())
    islands = gx.island_map(puzzle)
    rng = random.Random(seed)

    if not connections:
        evaluation = gx.evaluate(puzzle, connections, [], islands)
        solved = evaluation.valid and _apply_solution(puzzle, [], connections)
        return _result(
            puzzle, solved, label, 0, evaluation,
            "No candidate bridges exist." if not solved else "Solved.",
        )

    population = [
        _random_chromosome(puzzle, connections, islands, rng)
        for _ in range(population_size)
    ]
    best_chromosome: Chromosome = list(population[0])
    best_evaluation = gx.evaluate(puzzle, connections, best_chromosome, islands)

    def _info(evaluation: gx.Evaluation, generation: int) -> dict[str, Any]:
        return {
            "generation": generation,
            "fitness": evaluation.fitness,
            "degree_error": evaluation.degree_error,
            "crossings": evaluation.crossings,
            "components": evaluation.components,
            "solved": evaluation.valid,
            "algorithm": label,
            # A snapshot lets a GUI redraw the best board while searching.
            "chromosome": list(best_chromosome),
            "connections": [tuple(edge) for edge in connections],
        }

    for generation in range(1, generations + 1):
        evaluated = [
            gx.evaluate(puzzle, connections, chromosome, islands)
            for chromosome in population
        ]
        fitnesses = [item.fitness for item in evaluated]

        generation_best_index = max(range(len(population)), key=lambda i: fitnesses[i])
        if fitnesses[generation_best_index] > best_evaluation.fitness:
            best_chromosome = list(population[generation_best_index])
            best_evaluation = evaluated[generation_best_index]

        # Report before any early exit so the UI can watch every generation.
        if progress_callback is not None:
            progress_callback(generation, _info(best_evaluation, generation))
        if verbose and (generation == 1 or generation % 25 == 0 or generation == generations):
            print(
                f"MA generation {generation}/{generations} | "
                f"best fitness={best_evaluation.fitness:.6f} | "
                f"degree error={best_evaluation.degree_error} | "
                f"crossings={best_evaluation.crossings} | "
                f"components={best_evaluation.components}"
            )

        # A valid member of the current population already solves the puzzle.
        for index, evaluation in enumerate(evaluated):
            if evaluation.valid:
                applied = _apply_solution(puzzle, population[index], connections)
                message = (
                    "Solution found by evolution."
                    if applied else "Failed to apply solution."
                )
                return _result(puzzle, applied, label, generation, evaluation, message)

        # --- Memetic step: refine individuals before the next generation. ---
        ranked = sorted(range(len(population)), key=lambda i: fitnesses[i], reverse=True)
        refine = set(ranked[: max(1, local_search_elites)])
        sample_size = int(local_search_probability * population_size)
        if sample_size:
            refine.update(rng.sample(range(len(population)), min(sample_size, population_size)))
        for index in refine:
            improved = local_improve(
                puzzle, population[index], connections, islands, rng,
                local_search_iterations,
            )
            evaluation = gx.evaluate(puzzle, connections, improved, islands)
            population[index] = improved
            if evaluation.valid:
                applied = _apply_solution(puzzle, improved, connections)
                message = "Solution found by local search." if applied else "Failed to apply solution."
                return _result(puzzle, applied, label, generation, evaluation, message)
            if evaluation.fitness > best_evaluation.fitness:
                best_chromosome = list(improved)
                best_evaluation = evaluation

        # Refresh fitnesses after local refinement for selection.
        fitnesses = [
            gx.evaluate(puzzle, connections, chromosome, islands).fitness
            for chromosome in population
        ]

        # --- Evolutionary step: elitism, tournament, crossover, mutation. ---
        new_population = [
            list(population[index])
            for index in sorted(range(len(population)), key=lambda i: fitnesses[i], reverse=True)[:elitism_count]
        ]
        while len(new_population) < population_size:
            parent1 = _tournament_selection(population, fitnesses, rng, tournament_size)
            parent2 = _tournament_selection(population, fitnesses, rng, tournament_size)
            if rng.random() < crossover_rate:
                child1, child2 = _crossover(parent1, parent2, rng)
            else:
                child1, child2 = list(parent1), list(parent2)
            child1 = _mutate(child1, mutation_rate, rng)
            child1 = _repair_chromosome(puzzle, child1, connections, islands, rng)
            new_population.append(child1)
            if len(new_population) < population_size:
                child2 = _mutate(child2, mutation_rate, rng)
                child2 = _repair_chromosome(puzzle, child2, connections, islands, rng)
                new_population.append(child2)
        population = new_population

    if best_evaluation.valid:
        applied = _apply_solution(puzzle, best_chromosome, connections)
        return _result(
            puzzle, applied, label, generations, best_evaluation,
            "Solution found." if applied else "Failed to apply solution.",
        )
    message = (
        f"No valid solution found. Best fitness={best_evaluation.fitness:.6f}, "
        f"degree error={best_evaluation.degree_error}, "
        f"crossings={best_evaluation.crossings}, "
        f"components={best_evaluation.components}."
    )
    if verbose:
        print(f"MA: {message}")
    return _result(puzzle, False, label, generations, best_evaluation, message)


# Backward-compatible name used by the dispatcher and the UI.
solve_memetic = solve
