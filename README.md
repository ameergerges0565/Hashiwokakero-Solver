# Hashiwokakero Solver

A Python project for solving **Hashiwokakero** (also known as Hashi / Bridges)
puzzles.  The solver implements all three algorithms required by the course
project brief: **backtracking**, a **genetic algorithm (GA)** and a **memetic
algorithm (MA)**.

A valid solution must satisfy every rule of the puzzle:

1. Each island has exactly the number of bridges shown by its clue.
2. Bridges never cross each other.
3. All islands end up in one connected component.
4. At most two bridges connect the same pair of islands.

## How to run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
python main.py          # terminal UI (default)
python main.py --gui    # graphical Tkinter UI
python -m ui.gui        # GUI directly
pytest                  # test suite
```

The GUI (built with Tkinter, so no extra packages are needed) offers the same
workflow as the terminal UI in a window: enter rows/columns and island clues in
a grid of text boxes (multi-digit clues allowed), load a built-in example,
pick an algorithm and search settings, watch the best bridge network redrawn
live while solving, and see the finished solution on a canvas.

The terminal UI lets you:

* enter the grid dimensions and island values row by row, or load a built-in
  example,
* select **backtracking**, **genetic** or **memetic**,
* tune population size / generations for the evolutionary solvers,
* watch progress (fitness, degree errors, crossings, components) as the puzzle
  is solved, and
* see the final bridge network rendered as ASCII art (`─`, `═`, `│`, `║`).

Only `pytest` is needed as an external dependency; everything else uses the
Python standard library.

## Project structure

```
Hashiwokakero-Solver/
├── main.py                        # CLI entry point (launches the UI)
├── puzzle/                        # Puzzle, Island and Bridge model
│   ├── island.py
│   ├── bridge.py
│   └── puzzle.py                  # grid parsing, bridge rules, is_solved()
├── algorithms/
│   ├── backtracking.py            # systematic search with pruning
│   ├── genetic_algorithm.py       # chromosomes, crossover, mutation, fitness
│   ├── memetic_algorithm.py       # GA + local search (MA)
│   └── __init__.py                # solve_puzzle() dispatcher
├── graph/
│   └── graph_utils.py             # crossings, components, degrees, fitness
├── ui/
│   ├── interface.py               # terminal UI: input, choice, progress, results
│   └── gui.py                     # Tkinter GUI with live board rendering
├── utils/
│   └── visualization.py           # ASCII rendering of boards and solutions
├── tests/                         # pytest suite
├── requirements.txt
└── .gitignore
```

## Requirements coverage

| Brief requirement | Where it is implemented |
| --- | --- |
| Backtracking search with capacity/crossing pruning | `algorithms/backtracking.py`, `Puzzle.add_bridge()` |
| Chromosome representation, crossover, mutation | `algorithms/genetic_algorithm.py` |
| MA local search: swap bridge directions, merge isolated sub-networks | `algorithms/memetic_algorithm.py` (`local_improve`) |
| Graph theory: sub-networks and crossings checked during fitness | `graph/graph_utils.py` (`evaluate`, `connected_components`, `crossing_indices`) |
| UI: grid dimensions + island values, algorithm selection, live visualisation | `ui/interface.py` (terminal), `ui/gui.py` (Tkinter GUI), `utils/visualization.py` |

## Puzzle format

Each digit represents an island with that clue; `.` (or any other empty
character) represents an empty cell.  For example:

```
2.2
...
2.2
```

`Puzzle.from_string()` parses this format; the UI accepts the same rows typed
 interactively (spaces are ignored).
