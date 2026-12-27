"""The one interface a puzzle has to implement.

A model is the rules of a single-player puzzle with nothing else attached: no
rendering loop, no input, no clock. A *level* is plain data (lists, dicts,
strings, numbers) so it can be saved as JSON. A *state* is a position during
play and must be hashable (tuples, frozensets, strings), because the solver
remembers every position it has seen.
"""

from __future__ import annotations

import random
from typing import Any, Hashable


class Puzzle:
    """Subclass this and fill in the rule methods.

    ``generate`` may be as naive as you like: place things at random and
    return the level. Unsolvable, trivial and duplicate levels are found and
    dropped by the tool, so the generator does not have to be clever.
    """

    #: Shown in reports.
    name: str = "puzzle"
    #: Every number that shapes a level (board size, piece counts), with its default.
    defaults: dict[str, Any] = {}
    #: Colour roles for ``render`` characters: wall, floor, player, piece, goal,
    #: done, hazard, or a number 1-8 for a series colour. Unlisted characters
    #: are drawn as text on a floor tile.
    legend: dict[str, Any] = {}

    def __init__(self, **params: Any) -> None:
        unknown = sorted(set(params) - set(self.defaults))
        if unknown:
            known = ", ".join(sorted(self.defaults)) or "none"
            raise ValueError(f"unknown parameter(s) {unknown}; this puzzle has: {known}")
        self.params: dict[str, Any] = {**self.defaults, **params}

    # ---- the rules ------------------------------------------------------

    def generate(self, rng: random.Random) -> Any:
        """Return one random level as JSON-friendly data. Use only ``rng`` for randomness."""
        raise NotImplementedError

    def start(self, level: Any) -> Hashable:
        """The opening position of ``level``.

        Called once per level before any other rule method, on a puzzle object
        that is used for that level only, so the fixed parts of the board
        (walls, goals) can be kept on ``self`` instead of inside every state.
        """
        raise NotImplementedError

    def moves(self, state: Hashable) -> list[Hashable]:
        """Every move available in this position. Empty means stuck."""
        raise NotImplementedError

    def apply(self, state: Hashable, move: Hashable) -> Hashable:
        """The position after ``move``. Return a new state; never edit the old one."""
        raise NotImplementedError

    def solved(self, state: Hashable) -> bool:
        raise NotImplementedError

    # ---- optional hooks -------------------------------------------------

    def mutate(self, level: Any, rng: random.Random) -> Any:
        """Return a copy of ``level`` with one small random change; never edit ``level`` itself.

        Needed only for ``pack.evolve``. As with ``generate``, the result may
        be unsolvable or pointless: the tool finds out and drops it.
        """
        raise NotImplementedError

    def lost(self, state: Hashable) -> bool:
        """True when the position can be seen at a glance to be unwinnable.

        Optional: the solver finds every dead end on its own. Returning True
        for the obvious ones (a crate in a corner) only makes it faster.
        """
        return False

    def render(self, state: Hashable) -> list[str]:
        """The position as rows of characters, for the terminal and the report."""
        return [str(state)]

    def describe(self, move: Hashable) -> str:
        """A move as a player would say it."""
        return str(move)
