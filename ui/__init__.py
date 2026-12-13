"""User interface helpers."""

from .interface import (
    ALGORITHMS,
    choose_algorithm,
    choose_puzzle,
    display_result,
    make_progress_callback,
    read_grid_size,
    read_int,
    read_puzzle,
    read_search_settings,
    run,
)

def launch_gui() -> None:
    """Launch the Tkinter GUI (imported lazily so CLI use needs no display)."""
    from .gui import launch

    launch()


__all__ = [
    "ALGORITHMS",
    "choose_algorithm",
    "choose_puzzle",
    "display_result",
    "launch_gui",
    "make_progress_callback",
    "read_grid_size",
    "read_int",
    "read_puzzle",
    "read_search_settings",
    "run",
]
