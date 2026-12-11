"""Graphical user interface for the Hashiwokakero solver (Tkinter / stdlib).

The GUI covers the same requirements as the terminal UI — grid dimensions and
island values, algorithm selection, live progress and a rendered solution — but
presents them in a window.  Solving runs in a background thread so the window
stays responsive, and the current best bridge network is redrawn as the search
progresses.
"""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any, Sequence

from algorithms import ALGORITHMS, solve_puzzle
from puzzle.puzzle import Puzzle
from ui.interface import EXAMPLE_PUZZLES

MAX_GRID = 20
MAX_CLUE = 16  # eight neighbours, at most two bridges each


# ---------------------------------------------------------------------------
# Pure helpers (usable and testable without a display)
# ---------------------------------------------------------------------------


def grid_from_values(rows: int, cols: int, values: Sequence[str]) -> Puzzle:
    """Build a puzzle from a row-major list of cell strings.

    Blank cells, ``.`` and ``-`` mean "no island".  Clues may be multi-digit
    (the terminal parser only accepts one digit per cell, the GUI is friendlier).
    """
    if len(values) != rows * cols:
        raise ValueError(f"Expected {rows * cols} cells, got {len(values)}.")
    puzzle = Puzzle(rows, cols)
    island_id = 0
    for index, raw in enumerate(values):
        text = str(raw).strip()
        if not text or text in (".", "-"):
            continue
        if not text.isdigit():
            raise ValueError(f"Cell {index} is not a valid clue: {raw!r}.")
        clue = int(text)
        if clue > MAX_CLUE:
            raise ValueError(f"Clues cannot exceed {MAX_CLUE}.")
        row, col = divmod(index, cols)
        puzzle.add_island(island_id, row, col, clue)
        island_id += 1
    return puzzle


def values_from_puzzle(puzzle: Puzzle) -> list[str]:
    """Return a flat list of clue strings for populating the entry grid."""
    values = [""] * (puzzle.rows * puzzle.cols)
    for island in puzzle.islands:
        values[island.row * puzzle.cols + island.col] = str(island.clue)
    return values


def _clone_islands(puzzle: Puzzle) -> Puzzle:
    clone = Puzzle(puzzle.rows, puzzle.cols)
    for island in puzzle.islands:
        clone.add_island(island.id, island.row, island.col, island.clue)
    return clone


def clone_with_bridges(puzzle: Puzzle, bridges: Sequence[tuple[Any, Any, int]]) -> Puzzle:
    """Clone a puzzle and place the given ``(u, v, count)`` bridges."""
    clone = _clone_islands(puzzle)
    for u, v, count in bridges:
        try:
            clone.add_bridge(u, v, int(count))
        except ValueError:
            # Intermediate search states may be infeasible; skip that bridge.
            continue
    return clone


def configuration_puzzle(
    puzzle: Puzzle,
    connections: Sequence[tuple[Any, Any]],
    chromosome: Sequence[int],
) -> Puzzle:
    """Clone a puzzle with the bridges implied by a chromosome."""
    clone = _clone_islands(puzzle)
    for count, (u, v) in zip(chromosome, connections):
        if count > 0:
            try:
                clone.add_bridge(u, v, int(count))
            except ValueError:
                continue
    return clone


def cell_size(puzzle: Puzzle) -> int:
    """Pick a cell size that keeps the board inside a readable area."""
    span = max(puzzle.rows - 1, puzzle.cols - 1, 1)
    return max(18, min(56, int(540 / span)))


def draw_puzzle(canvas: tk.Canvas, puzzle: Puzzle) -> None:
    """Render islands and bridges on a Tkinter canvas."""
    canvas.delete("all")
    cell = cell_size(puzzle)
    margin = cell // 2 + 8
    width = 2 * margin + (puzzle.cols - 1) * cell
    height = 2 * margin + (puzzle.rows - 1) * cell
    canvas.configure(width=width, height=height, scrollregion=(0, 0, width, height))

    def point(island: Any) -> tuple[int, int]:
        return (
            margin + island.col * cell,
            margin + island.row * cell,
        )

    for bridge in puzzle.bridges:
        x1, y1 = point(bridge.island1)
        x2, y2 = point(bridge.island2)
        if bridge.count == 2:
            if y1 == y2:  # horizontal double bridge
                canvas.create_line(x1, y1 - 3, x2, y2 - 3, fill="#1f5f99", width=2)
                canvas.create_line(x1, y1 + 3, x2, y2 + 3, fill="#1f5f99", width=2)
            else:  # vertical double bridge
                canvas.create_line(x1 - 3, y1, x2 - 3, y2, fill="#1f5f99", width=2)
                canvas.create_line(x1 + 3, y1, x2 + 3, y2, fill="#1f5f99", width=2)
        else:
            canvas.create_line(x1, y1, x2, y2, fill="#1f5f99", width=2)

    radius = cell * 0.32
    for island in puzzle.islands:
        x, y = point(island)
        canvas.create_oval(
            x - radius, y - radius, x + radius, y + radius,
            fill="white", outline="#222222", width=2,
        )
        canvas.create_text(
            x, y, text=str(island.clue),
            font=("TkDefaultFont", max(8, int(cell * 0.34)), "bold"),
            fill="#222222",
        )


# ---------------------------------------------------------------------------
# Tkinter application
# ---------------------------------------------------------------------------


class HashiGUI:
    """Tkinter window for entering, solving and viewing Hashi puzzles."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Hashiwokakero Solver")
        self.messages: queue.Queue[tuple[Any, ...]] = queue.Queue()
        self.solving = False
        self.source: Puzzle | None = None
        self.progress_count = 0
        self.rows_var = tk.IntVar(value=3)
        self.cols_var = tk.IntVar(value=3)
        self.algorithm_var = tk.StringVar(value=ALGORITHMS[2])
        self.example_var = tk.StringVar(value=next(iter(EXAMPLE_PUZZLES)))
        self.population_var = tk.StringVar(value="100")
        self.generations_var = tk.StringVar(value="300")
        self.status_var = tk.StringVar(value="Ready.")
        self.cell_vars: list[tk.StringVar] = []
        self._build_widgets()
        self._load_example()
        self.root.after(100, self._poll_queue)

    def _build_widgets(self) -> None:
        root = self.root
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main = ttk.Frame(root, padding=10)
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # --- Top: dimensions and examples ---
        top = ttk.Frame(main)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(top, text="Rows:").grid(row=0, column=0, padx=(0, 4))
        ttk.Spinbox(top, from_=1, to=MAX_GRID, width=5, textvariable=self.rows_var).grid(
            row=0, column=1
        )
        ttk.Label(top, text="Columns:").grid(row=0, column=2, padx=(8, 4))
        ttk.Spinbox(top, from_=1, to=MAX_GRID, width=5, textvariable=self.cols_var).grid(
            row=0, column=3
        )
        ttk.Button(top, text="Build grid", command=self._build_grid_from_spinboxes).grid(
            row=0, column=4, padx=(8, 0)
        )
        ttk.Label(top, text="Example:").grid(row=0, column=5, padx=(16, 4))
        example = ttk.Combobox(
            top, textvariable=self.example_var,
            values=list(EXAMPLE_PUZZLES), state="readonly", width=12,
        )
        example.grid(row=0, column=6)
        ttk.Button(top, text="Load", command=self._load_example).grid(row=0, column=7, padx=(4, 0))
        ttk.Button(top, text="Clear", command=self._clear_grid).grid(row=0, column=8, padx=(4, 0))

        # --- Middle: entry grid + board/log ---
        pane = ttk.PanedWindow(main, orient=tk.HORIZONTAL)
        pane.grid(row=1, column=0, sticky="nsew")

        left = ttk.Frame(pane, padding=(0, 0, 8, 0))
        ttk.Label(left, text="Island clues (blank = empty cell)").pack(anchor="w")
        self.grid_frame = ttk.Frame(left)
        self.grid_frame.pack(anchor="nw", pady=(4, 0))
        pane.add(left, weight=1)

        right = ttk.Frame(pane)
        board_frame = ttk.LabelFrame(right, text="Board", padding=6)
        board_frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(board_frame, background="white", highlightthickness=1,
                                highlightbackground="#888888")
        self.canvas.pack(anchor="nw")
        log_frame = ttk.LabelFrame(right, text="Progress", padding=4)
        log_frame.pack(fill="both", expand=True, pady=(8, 0))
        self.log = ScrolledText(log_frame, height=8, wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True)
        pane.add(right, weight=2)

        # --- Bottom: solver controls ---
        bottom = ttk.Frame(main)
        bottom.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(bottom, text="Algorithm:").grid(row=0, column=0, padx=(0, 4))
        ttk.Combobox(
            bottom, textvariable=self.algorithm_var,
            values=list(ALGORITHMS), state="readonly", width=12,
        ).grid(row=0, column=1)
        ttk.Label(bottom, text="Population:").grid(row=0, column=2, padx=(12, 4))
        ttk.Entry(bottom, textvariable=self.population_var, width=7).grid(row=0, column=3)
        ttk.Label(bottom, text="Generations:").grid(row=0, column=4, padx=(12, 4))
        ttk.Entry(bottom, textvariable=self.generations_var, width=7).grid(row=0, column=5)
        self.solve_button = ttk.Button(bottom, text="Solve", command=self._start_solve)
        self.solve_button.grid(row=0, column=6, padx=(16, 0))
        ttk.Label(main, textvariable=self.status_var, foreground="#444444").grid(
            row=3, column=0, sticky="w", pady=(6, 0)
        )

    # -- grid management ---------------------------------------------------

    def _build_grid(self, rows: int, cols: int, values: Sequence[str] | None = None) -> None:
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.cell_vars = []
        values = values or [""] * (rows * cols)
        for index in range(rows * cols):
            var = tk.StringVar(value=values[index] if index < len(values) else "")
            ttk.Entry(self.grid_frame, textvariable=var,
                      width=3, justify=tk.CENTER).grid(
                row=index // cols, column=index % cols, padx=1, pady=1
            )
            self.cell_vars.append(var)

    def _build_grid_from_spinboxes(self) -> None:
        try:
            rows, cols = int(self.rows_var.get()), int(self.cols_var.get())
            if not (1 <= rows <= MAX_GRID and 1 <= cols <= MAX_GRID):
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showerror("Invalid size", f"Use sizes between 1 and {MAX_GRID}.")
            return
        self._build_grid(rows, cols)
        draw_puzzle(self.canvas, Puzzle(rows, cols))
        self.status_var.set(f"Empty {rows}x{cols} grid ready.")

    def _read_entries(self) -> list[str]:
        return [var.get() for var in self.cell_vars]

    def _load_example(self) -> None:
        name = self.example_var.get()
        puzzle = Puzzle.from_string(EXAMPLE_PUZZLES[name])
        self.rows_var.set(puzzle.rows)
        self.cols_var.set(puzzle.cols)
        self._build_grid(puzzle.rows, puzzle.cols, values_from_puzzle(puzzle))
        draw_puzzle(self.canvas, puzzle)
        self.status_var.set(f"Loaded example '{name}'.")

    def _clear_grid(self) -> None:
        for var in self.cell_vars:
            var.set("")
        self._build_grid_from_spinboxes()

    # -- logging -----------------------------------------------------------

    def _log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    # -- solving -----------------------------------------------------------

    def _start_solve(self) -> None:
        if self.solving:
            return
        try:
            rows, cols = int(self.rows_var.get()), int(self.cols_var.get())
            if not (1 <= rows <= MAX_GRID and 1 <= cols <= MAX_GRID):
                raise ValueError
            source = grid_from_values(rows, cols, self._read_entries())
        except (ValueError, tk.TclError) as exc:
            messagebox.showerror("Invalid puzzle", str(exc))
            return

        algorithm = self.algorithm_var.get()
        settings: dict[str, Any] = {}
        try:
            if algorithm != "backtracking":
                settings["population_size"] = int(self.population_var.get())
                settings["generations"] = int(self.generations_var.get())
                if settings["population_size"] < 2 or settings["generations"] < 1:
                    raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid settings", "Population must be >= 2 and generations >= 1."
            )
            return

        self.source = source
        self.progress_count = 0
        draw_puzzle(self.canvas, source)
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self._log(f"Solving with {algorithm} ...")
        self.solving = True
        self.solve_button.configure(state="disabled")
        self.status_var.set("Solving ...")

        thread = threading.Thread(
            target=self._worker, args=(source, algorithm, settings), daemon=True
        )
        thread.start()

    def _worker(self, source: Puzzle, algorithm: str, settings: dict[str, Any]) -> None:
        def progress(step: int, info: dict[str, Any]) -> None:
            self.messages.put(("progress", step, info))

        try:
            report = solve_puzzle(
                source, algorithm=algorithm,
                progress_callback=progress, **settings,
            )
            self.messages.put(("done", report, source))
        except Exception as exc:  # keep the GUI alive on solver errors
            self.messages.put(("error", repr(exc)))

    def _poll_queue(self) -> None:
        while not self.messages.empty():
            message = self.messages.get()
            if message[0] == "progress":
                self._handle_progress(message[1], message[2])
            elif message[0] == "done":
                self._handle_done(message[1], message[2])
            else:
                self.solving = False
                self.solve_button.configure(state="normal")
                self.status_var.set("Error.")
                messagebox.showerror("Solver error", str(message[1]))
                self._log(f"Error: {message[1]}")
        self.root.after(100, self._poll_queue)

    def _handle_progress(self, step: int, info: dict[str, Any]) -> None:
        self.progress_count += 1
        if step <= 3 or step % 25 == 0 or info.get("solved"):
            self._log(
                f"step {step:>5} | fitness={info.get('fitness', 0):.5f} | "
                f"degree err={info.get('degree_error', 'n/a')} | "
                f"crossings={info.get('crossings', 'n/a')} | "
                f"components={info.get('components', 'n/a')}"
            )
        if self.progress_count % 5 == 0 or info.get("solved"):
            self._draw_snapshot(info)

    def _draw_snapshot(self, info: dict[str, Any]) -> None:
        if self.source is None:
            return
        if "chromosome" in info and "connections" in info:
            snapshot = configuration_puzzle(
                self.source, info["connections"], info["chromosome"]
            )
        elif "bridges" in info:
            snapshot = clone_with_bridges(self.source, info["bridges"])
        else:
            return
        draw_puzzle(self.canvas, snapshot)

    def _handle_done(self, report: dict[str, Any], puzzle: Puzzle) -> None:
        self.solving = False
        self.solve_button.configure(state="normal")
        draw_puzzle(self.canvas, puzzle)
        self._log(
            f"Finished: solved={report['solved']}, steps={report['generations']}, "
            f"fitness={report['fitness']:.6f}, degree error={report['degree_error']}, "
            f"crossings={report['crossings']}, components={report['components']}."
        )
        self.status_var.set(
            "Solved." if report["solved"] else "No solution found."
        )
        if report["solved"]:
            messagebox.showinfo("Hashiwokakero", "Puzzle solved!")


def launch() -> None:
    """Create the window and start the Tk event loop."""
    root = tk.Tk()
    HashiGUI(root)
    root.mainloop()


if __name__ == "__main__":
    launch()
