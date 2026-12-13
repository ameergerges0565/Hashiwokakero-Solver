
import platform
import time
import statistics
import csv

from collections import defaultdict

import matplotlib.pyplot as plt

from puzzle.puzzle import Puzzle
from algorithms import solve_puzzle


# ==================================================
# SETTINGS
# ==================================================

RUNS = 30
POPULATION_SIZE = 100
GENERATIONS = 300

# Run the complete benchmark
TEST_COMPLEX_BACKTRACKING_ONLY = False


# ==================================================
# PUZZLES
# ==================================================

PUZZLES = {
    "Square": "2.2\n...\n2.2",

    "Uneven": "2...3\n.....\n1...2",

    "Large": "2.2.2\n.....\n.....\n.....\n2.2.2",

    "Complex": (
        "2.3.3.3.2\n"
        "3.4.4.4.3\n"
        "3.4.4.4.3\n"
        "3.4.4.4.3\n"
        "2.3.3.3.2"
    ),
}

ALGORITHMS = ["backtracking", "genetic", "memetic"]


# ==================================================
# TEST: BACKTRACKING ON COMPLEX
# ==================================================

def test_complex_backtracking():

    print("=" * 65)
    print("Testing Backtracking on Complex Puzzle")
    print("=" * 65)

    times = []
    solved_count = 0

    for run in range(RUNS):

        puzzle = Puzzle.from_string(PUZZLES["Complex"])

        start = time.perf_counter()

        result = solve_puzzle(
            puzzle,
            algorithm="backtracking",
            progress_callback=None
        )

        elapsed = time.perf_counter() - start
        times.append(elapsed)

        if result["solved"]:
            solved_count += 1

        print(
            f"Run {run + 1}/{RUNS}"
            f" | Solved: {result['solved']}"
            f" | Time: {elapsed:.6f} seconds"
        )

    average = statistics.mean(times)
    minimum = min(times)
    maximum = max(times)
    std_dev = statistics.stdev(times) if len(times) > 1 else 0.0

    print("\n" + "=" * 65)
    print("FINAL RESULTS")
    print("=" * 65)

    print(f"Solved: {solved_count}/{RUNS}")
    print(f"Success rate: {solved_count / RUNS * 100:.2f}%")
    print(f"Average time: {average:.6f} seconds")
    print(f"Minimum time: {minimum:.6f} seconds")
    print(f"Maximum time: {maximum:.6f} seconds")
    print(f"Standard deviation: {std_dev:.6f} seconds")

    print("\nBacktracking test completed.")


# ==================================================
# PART 1: PERFORMANCE BENCHMARK
# ==================================================

def run_performance_benchmark():

    print("=" * 65)
    print("HASHIWOKAKERO - PERFORMANCE BENCHMARK")
    print("=" * 65)

    print("Python Version:", platform.python_version())
    print("Runs:", RUNS)
    print("Population Size:", POPULATION_SIZE)
    print("Generations:", GENERATIONS)

    benchmark_rows = []

    for puzzle_name, puzzle_text in PUZZLES.items():

        print(f"\n{'=' * 65}")
        print(f"Puzzle: {puzzle_name}")
        print("=" * 65)

        for algorithm in ALGORITHMS:

            times = []
            solved_count = 0

            print(f"\nRunning {algorithm}...")

            for seed in range(RUNS):

                puzzle = Puzzle.from_string(puzzle_text)

                settings = {}

                if algorithm in ("genetic", "memetic"):

                    settings = {
                        "population_size": POPULATION_SIZE,
                        "generations": GENERATIONS,
                        "seed": seed,
                    }

                start = time.perf_counter()

                result = solve_puzzle(
                    puzzle,
                    algorithm=algorithm,
                    progress_callback=None,
                    **settings
                )

                elapsed = time.perf_counter() - start
                times.append(elapsed)

                if result["solved"]:
                    solved_count += 1

                print(
                    f"Run {seed + 1}/{RUNS}"
                    f" | Solved: {result['solved']}"
                    f" | Time: {elapsed:.6f}s"
                )

            average = statistics.mean(times)
            minimum = min(times)
            maximum = max(times)

            std_dev = (
                statistics.stdev(times)
                if len(times) > 1
                else 0.0
            )

            success_rate = solved_count / RUNS * 100

            print("\nResults:")
            print(f"Solved: {solved_count}/{RUNS}")
            print(f"Success Rate: {success_rate:.2f}%")
            print(f"Average: {average:.9f} seconds")
            print(f"Minimum: {minimum:.9f} seconds")
            print(f"Maximum: {maximum:.9f} seconds")
            print(f"Standard Deviation: {std_dev:.9f} seconds")

            benchmark_rows.append({
                "puzzle": puzzle_name,
                "algorithm": algorithm,
                "runs": RUNS,
                "solved": solved_count,
                "success_rate_percent": success_rate,
                "average_time_seconds": average,
                "minimum_time_seconds": minimum,
                "maximum_time_seconds": maximum,
                "standard_deviation_seconds": std_dev,
                "population_size": (
                    POPULATION_SIZE
                    if algorithm in ("genetic", "memetic")
                    else "N/A"
                ),
                "generations": (
                    GENERATIONS
                    if algorithm in ("genetic", "memetic")
                    else "N/A"
                ),
            })

    # Save performance results

    csv_filename = "benchmark_results.csv"

    fieldnames = [
        "puzzle",
        "algorithm",
        "runs",
        "solved",
        "success_rate_percent",
        "average_time_seconds",
        "minimum_time_seconds",
        "maximum_time_seconds",
        "standard_deviation_seconds",
        "population_size",
        "generations",
    ]

    with open(
        csv_filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(benchmark_rows)

    print("\n" + "=" * 65)
    print("PERFORMANCE RESULTS SAVED")
    print(f"File: {csv_filename}")
    print("=" * 65)


# ==================================================
# PART 2: CONVERGENCE DATA COLLECTION
# ==================================================

def run_convergence_experiments():

    print("\n" + "=" * 65)
    print("COLLECTING CONVERGENCE DATA")
    print("=" * 65)

    all_runs = {}

    for puzzle_name, puzzle_text in PUZZLES.items():

        print(f"\nPuzzle: {puzzle_name}")

        for algorithm in ("genetic", "memetic"):

            print(f"\nAlgorithm: {algorithm}")

            all_runs[(puzzle_name, algorithm)] = []

            for seed in range(RUNS):

                puzzle = Puzzle.from_string(puzzle_text)
                history = []

                def progress_callback(step, info):

                    history.append({
                        "generation": info["generation"],
                        "fitness": info["fitness"],
                    })

                settings = {
                    "population_size": POPULATION_SIZE,
                    "generations": GENERATIONS,
                    "seed": seed,
                }

                result = solve_puzzle(
                    puzzle,
                    algorithm=algorithm,
                    progress_callback=progress_callback,
                    **settings
                )

                all_runs[(puzzle_name, algorithm)].append({
                    "seed": seed,
                    "history": history,
                    "solved": result["solved"],
                })

                print(
                    f"Run {seed + 1}/{RUNS}"
                    f" | Solved: {result['solved']}"
                    f" | Recorded generations: {len(history)}"
                )

    # ==================================================
    # PART 3: ALIGN ALL RUNS BY GENERATION
    # ==================================================

    print("\nAligning convergence data...")

    convergence_data = []

    for (puzzle_name, algorithm), runs in all_runs.items():

        max_generation = max(
            (
                item["generation"]
                for run in runs
                for item in run["history"]
            ),
            default=0
        )

        for run in runs:

            history_by_generation = {
                item["generation"]: item["fitness"]
                for item in run["history"]
            }

            last_fitness = None

            for generation in range(1, max_generation + 1):

                if generation in history_by_generation:

                    last_fitness = history_by_generation[generation]
                    record_type = "observed"

                elif last_fitness is not None:

                    record_type = "carried_forward"

                else:
                    continue

                convergence_data.append({
                    "puzzle": puzzle_name,
                    "algorithm": algorithm,
                    "seed": run["seed"],
                    "generation": generation,
                    "fitness": last_fitness,
                    "record_type": record_type,
                })

    # ==================================================
    # PART 4: SAVE CONVERGENCE DATA
    # ==================================================

    csv_filename = "convergence_data_aligned.csv"

    with open(
        csv_filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as csvfile:

        fieldnames = [
            "puzzle",
            "algorithm",
            "seed",
            "generation",
            "fitness",
            "record_type",
        ]

        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(convergence_data)

    print(f"\nConvergence data saved to: {csv_filename}")

    # ==================================================
    # PART 5: CALCULATE AVERAGE FITNESS
    # ==================================================

    grouped_data = defaultdict(list)

    for item in convergence_data:

        key = (
            item["puzzle"],
            item["algorithm"],
            item["generation"],
        )

        grouped_data[key].append(item["fitness"])

    # ==================================================
    # PART 6: DRAW CONVERGENCE PLOTS
    # ==================================================

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(13, 9),
        sharey=True
    )

    axes = axes.flatten()

    for ax, puzzle_name in zip(axes, PUZZLES.keys()):

        for algorithm in ("genetic", "memetic"):

            generations = []
            mean_fitness = []
            std_fitness = []

            available_generations = sorted(
                generation
                for puzzle, alg, generation in grouped_data
                if puzzle == puzzle_name and alg == algorithm
            )

            for generation in available_generations:

                values = grouped_data[
                    (puzzle_name, algorithm, generation)
                ]

                generations.append(generation)
                mean_fitness.append(statistics.mean(values))

                if len(values) > 1:
                    std_fitness.append(statistics.stdev(values))
                else:
                    std_fitness.append(0.0)

            if generations:

                if algorithm == "genetic":

                    ax.plot(
                        generations,
                        mean_fitness,
                        marker="o",
                        markersize=6,
                        label="Genetic"
                    )

                else:

                    ax.plot(
                        generations,
                        mean_fitness,
                        marker="s",
                        markerfacecolor="none",
                        markeredgewidth=2,
                        markersize=8,
                        label="Memetic"
                    )

                lower = [
                    max(0, mean - std)
                    for mean, std in zip(mean_fitness, std_fitness)
                ]

                upper = [
                    min(1, mean + std)
                    for mean, std in zip(mean_fitness, std_fitness)
                ]

                ax.fill_between(
                    generations,
                    lower,
                    upper,
                    alpha=0.15
                )

        ax.set_title(f"{puzzle_name} Puzzle")
        ax.set_xlabel("Generation")
        ax.set_ylim(0, 1.05)
        ax.grid(True)
        ax.legend()

    axes[0].set_ylabel("Average Best Fitness")
    axes[2].set_ylabel("Average Best Fitness")

    fig.suptitle(
        "Genetic and Memetic Convergence Comparison"
    )

    plt.tight_layout()

    plot_filename = "convergence_comparison_aligned.png"

    plt.savefig(
        plot_filename,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    print(f"\nConvergence plot saved to: {plot_filename}")
    print("\nAll benchmark tasks completed.")


# ==================================================
# MAIN
# ==================================================

if __name__ == "__main__":

    if TEST_COMPLEX_BACKTRACKING_ONLY:

        test_complex_backtracking()

    else:

        run_performance_benchmark()
        run_convergence_experiments()
