
from __future__ import annotations

import random
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from graph import graph_utils as gx


Connection = Tuple[Any, Any]
Chromosome = List[int]
ProgressCallback = Optional[Callable[[int, dict], None]]


def _island_map(puzzle) -> Dict[Any, Any]:
    return {island.id: island for island in puzzle.islands}


def _edge_crosses(
    puzzle,
    edge1: Connection,
    edge2: Connection,
    islands: Dict[Any, Any],
) -> bool:
    return gx.edge_crosses(puzzle, edge1, edge2, islands)


def _crossing_pairs(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
    islands: Dict[Any, Any],
) -> List[Tuple[int, int]]:
    return gx.crossing_indices(puzzle, connections, chromosome, islands)


def _degrees(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
) -> Dict[Any, int]:
    degree = {island.id: 0 for island in puzzle.islands}

    for count, (island1_id, island2_id) in zip(chromosome, connections):
        degree[island1_id] += count
        degree[island2_id] += count

    return degree


def _component_count(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
) -> int:
    return gx.component_count(puzzle, connections, chromosome)


# Calculate chromosome fitness.
def _evaluate(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
    islands: Dict[Any, Any],
) -> Tuple[float, bool, Dict[str, Any]]:

    evaluation = gx.evaluate(puzzle, connections, chromosome, islands)

    details = {
        "degree_error": evaluation.degree_error,
        "crossings": evaluation.crossings,
        "components": evaluation.components,
        "degrees": evaluation.degrees,
    }

    return evaluation.fitness, evaluation.valid, details


# Fix invalid bridge counts.
def _repair_chromosome(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
    islands: Dict[Any, Any],
    rng: random.Random,
) -> Chromosome:

    genes = [max(0, min(2, int(value))) for value in chromosome]

    requirements = {
        island.id: island.required_bridges
        for island in puzzle.islands
    }

    for _ in range(max(1, len(puzzle.islands) * 3)):

        degree = _degrees(puzzle, genes, connections)

        overfull = [
            island_id
            for island_id, value in degree.items()
            if value > requirements[island_id]
        ]

        if not overfull:
            break

        rng.shuffle(overfull)
        changed = False

        for island_id in overfull:

            incident = [
                i
                for i, edge in enumerate(connections)
                if genes[i] > 0 and island_id in edge
            ]

            rng.shuffle(incident)

            for i in incident:
                if genes[i] > 0:
                    genes[i] -= 1
                    changed = True
                    break

        if not changed:
            break

    for _ in range(3):

        order = list(range(len(connections)))
        rng.shuffle(order)

        made_change = False

        for i in order:

            island1_id, island2_id = connections[i]

            degree = _degrees(puzzle, genes, connections)

            remaining1 = requirements[island1_id] - degree[island1_id]
            remaining2 = requirements[island2_id] - degree[island2_id]

            if remaining1 <= 0 or remaining2 <= 0 or genes[i] >= 2:
                continue

            if genes[i] == 0:
                candidate = list(genes)
                candidate[i] = 1

                if _crossing_pairs(
                    puzzle, candidate, connections, islands
                ):
                    continue

            amount = min(2 - genes[i], remaining1, remaining2)

            if amount <= 0:
                continue

            if amount == 2 and rng.random() < 0.35:
                amount = 1

            genes[i] += amount
            made_change = True

        if not made_change:
            break

    return genes


def _random_chromosome(
    puzzle,
    connections: Sequence[Connection],
    islands: Dict[Any, Any],
    rng: random.Random,
) -> Chromosome:

    genes = [rng.randint(0, 2) for _ in connections]

    return _repair_chromosome(
        puzzle, genes, connections, islands, rng
    )


# Select a parent.
def _tournament_selection(
    population: Sequence[Chromosome],
    fitnesses: Sequence[float],
    rng: random.Random,
    tournament_size: int = 3,
) -> Chromosome:

    size = min(tournament_size, len(population))
    candidates = rng.sample(range(len(population)), size)
    winner = max(candidates, key=lambda index: fitnesses[index])

    return list(population[winner])


# Combine two parents.
def _crossover(
    parent1: Sequence[int],
    parent2: Sequence[int],
    rng: random.Random,
) -> Tuple[Chromosome, Chromosome]:

    child1 = []
    child2 = []

    for gene1, gene2 in zip(parent1, parent2):

        if rng.random() < 0.5:
            child1.append(gene1)
            child2.append(gene2)
        else:
            child1.append(gene2)
            child2.append(gene1)

    return child1, child2


# Change some genes.
def _mutate(
    chromosome: Sequence[int],
    mutation_rate: float,
    rng: random.Random,
) -> Chromosome:

    mutated = list(chromosome)

    for i in range(len(mutated)):

        if rng.random() < mutation_rate:
            choices = [
                value
                for value in (0, 1, 2)
                if value != mutated[i]
            ]

            mutated[i] = rng.choice(choices)

    return mutated


def _apply_solution(
    puzzle,
    chromosome: Sequence[int],
    connections: Sequence[Connection],
) -> bool:

    old_bridges = [
        (bridge.island1.id, bridge.island2.id, bridge.count)
        for bridge in puzzle.bridges
    ]

    try:
        puzzle.reset_puzzle()

        for count, (island1_id, island2_id) in zip(
            chromosome, connections
        ):
            if count > 0:
                puzzle.add_bridge(island1_id, island2_id, count)

        return True

    except (ValueError, AttributeError):

        try:
            puzzle.reset_puzzle()

            for island1_id, island2_id, count in old_bridges:
                puzzle.add_bridge(island1_id, island2_id, count)

        except (ValueError, AttributeError):
            pass

        return False


# Run the Genetic Algorithm.
def genetic_algorithm(
    puzzle,
    population_size: int = 100,
    generations: int = 500,
    crossover_rate: float = 0.8,
    mutation_rate: float = 0.05,
    elitism_count: int = 2,
    tournament_size: int = 3,
    seed: Optional[int] = None,
    progress_callback: ProgressCallback = None,
    verbose: bool = False,
) -> bool:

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

    if not puzzle.islands:
        return True

    total_required = sum(
        island.required_bridges for island in puzzle.islands
    )

    if total_required % 2 != 0:
        return False

    connections = puzzle.find_possible_connections()
    islands = _island_map(puzzle)

    rng = random.Random(seed)

    if not connections:
        empty = []

        _, valid, _ = _evaluate(
            puzzle, empty, connections, islands
        )

        return (
            _apply_solution(puzzle, empty, connections)
            if valid
            else False
        )

    population = [
        _random_chromosome(puzzle, connections, islands, rng)
        for _ in range(population_size)
    ]

    best_chromosome = None
    best_fitness = -1.0
    best_details = None

    for generation in range(generations):

        evaluated = [
            _evaluate(puzzle, chromosome, connections, islands)
            for chromosome in population
        ]

        fitnesses = [item[0] for item in evaluated]

        generation_best_index = max(
            range(len(population)),
            key=lambda index: fitnesses[index],
        )

        if fitnesses[generation_best_index] > best_fitness:

            best_fitness = fitnesses[generation_best_index]
            best_chromosome = list(
                population[generation_best_index]
            )
            best_details = evaluated[generation_best_index][2]

        # Check whether the current generation contains a valid solution.
        solution_index = next(
            (
                index
                for index, (_, valid, _) in enumerate(evaluated)
                if valid
            ),
            None,
        )

        # Record the generation before stopping.
        if progress_callback is not None:

            progress_callback(
                generation + 1,
                {
                    "generation": generation + 1,
                    "fitness": best_fitness,
                    "degree_error": best_details["degree_error"],
                    "crossings": best_details["crossings"],
                    "components": best_details["components"],
                    "solved": solution_index is not None,
                    "algorithm": "genetic",
                    "chromosome": list(
                        population[generation_best_index]
                    ),
                    "connections": [
                        tuple(edge) for edge in connections
                    ],
                },
            )

        # Stop if a valid solution was found.
        if solution_index is not None:

            if verbose:
                print(
                    f"GA: solution found at generation "
                    f"{generation + 1} "
                    f"(fitness={fitnesses[solution_index]:.6f})."
                )

            return _apply_solution(
                puzzle,
                population[solution_index],
                connections,
            )

        if verbose and (
            generation == 0
            or (generation + 1) % 25 == 0
            or generation == generations - 1
        ):

            print(
                f"Generation {generation + 1}/{generations} "
                f"| best fitness={best_fitness:.6f} "
                f"| degree error={best_details['degree_error']} "
                f"| crossings={best_details['crossings']} "
                f"| components={best_details['components']}"
            )

        ranked_indices = sorted(
            range(len(population)),
            key=lambda index: fitnesses[index],
            reverse=True,
        )

        new_population = [
            list(population[index])
            for index in ranked_indices[:elitism_count]
        ]

        while len(new_population) < population_size:

            parent1 = _tournament_selection(
                population, fitnesses, rng, tournament_size
            )

            parent2 = _tournament_selection(
                population, fitnesses, rng, tournament_size
            )

            if rng.random() < crossover_rate:
                child1, child2 = _crossover(
                    parent1, parent2, rng
                )
            else:
                child1, child2 = list(parent1), list(parent2)

            child1 = _mutate(child1, mutation_rate, rng)

            child1 = _repair_chromosome(
                puzzle, child1, connections, islands, rng
            )

            new_population.append(child1)

            if len(new_population) < population_size:

                child2 = _mutate(
                    child2, mutation_rate, rng
                )

                child2 = _repair_chromosome(
                    puzzle, child2, connections, islands, rng
                )

                new_population.append(child2)

        population = new_population

    if verbose:
        print(
            f"GA: no valid solution found. "
            f"Best fitness reached: {best_fitness:.6f}"
        )

    return False


solve_genetic_algorithm = genetic_algorithm
