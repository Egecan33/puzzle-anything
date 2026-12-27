"""`pz verify`: prove the model is sound before trusting anything measured on it."""

from __future__ import annotations

import json
import random
from typing import Any

from .pack import has_mutate, load_puzzle_class
from .puzzle import Puzzle
from .solve import DEAD, explore

KNOWN = ("length", "states", "traps", "branching", "shortest_solutions", "only_moves", "difficulty",
         "clear.new", "clear.regular", "clear.expert")


def _row(status: str, check: str, detail: str) -> dict[str, str]:
    return {"status": status, "check": check, "detail": detail}


class _NoHints(Puzzle):
    """The same rules with ``lost`` switched off, to test what ``lost`` claims."""

    def __init__(self, inner: Puzzle) -> None:
        self.inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def start(self, level):
        return self.inner.start(level)

    def moves(self, state):
        return self.inner.moves(state)

    def apply(self, state, move):
        return self.inner.apply(state, move)

    def solved(self, state):
        return self.inner.solved(state)

    def lost(self, state):
        return False


def verify(cfg: dict[str, Any], samples: int = 30) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    try:
        cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
        base = cls(**cfg["params"])
    except Exception as e:  # noqa: BLE001 - whatever the model raises is the finding
        return [_row("fail", "loads", f"{type(e).__name__}: {e}")]
    rows.append(_row("ok", "loads", f"{base.name}: {len(cls.defaults)} parameter(s)"))

    def make(i: int):
        rng = random.Random(f"verify:{i}")
        params = dict(cfg["params"])
        for name in sorted(cfg["vary"]):
            params[name] = rng.choice(cfg["vary"][name])
        puzzle = cls(**params)
        return puzzle, puzzle.generate(rng)

    # generator
    try:
        levels = []
        for i in range(samples):
            puzzle, level = make(i)
            if json.loads(json.dumps(level)) != level:
                raise ValueError("a level must survive a JSON round trip: use lists, dicts, strings and numbers")
            if make(i)[1] != level:
                raise ValueError("the same seed gave two different levels: use only the rng that is passed in")
            levels.append((puzzle, level))
        rows.append(_row("ok", "generator", f"{samples} levels, JSON-safe, the same seed gives the same level"))
    except Exception as e:  # noqa: BLE001
        rows.append(_row("fail", "generator", f"{type(e).__name__}: {e}"))
        return rows

    # rules
    try:
        steps = 0
        for i, (puzzle, level) in enumerate(levels):
            rng = random.Random(f"walk:{i}")
            state = puzzle.start(level)
            width = None
            for _ in range(60):
                hash(state)
                picture = puzzle.render(state)
                if not picture or len({len(r) for r in picture}) != 1:
                    raise ValueError("render must return rows of equal length")
                if width is not None and (len(picture), len(picture[0])) != width:
                    raise ValueError("render changed size during a level")
                width = (len(picture), len(picture[0]))
                if puzzle.solved(state) or puzzle.lost(state):
                    break
                moves = puzzle.moves(state)
                if not isinstance(moves, list):
                    raise ValueError("moves must return a list")
                if not moves:
                    break
                before = repr(state)
                move = rng.choice(moves)
                nxt = puzzle.apply(state, move)
                if repr(state) != before:
                    raise ValueError("apply changed the position it was given: return a new state instead")
                if nxt is None:
                    raise ValueError(f"apply returned None for the legal move {move!r}")
                if puzzle.apply(state, move) != nxt:
                    raise ValueError("the same move from the same position gave two results: rules must not be random")
                puzzle.describe(move)
                state = nxt
                steps += 1
        rows.append(_row("ok", "rules run", f"{steps} moves played, positions hashable and left untouched"))
    except Exception as e:  # noqa: BLE001
        rows.append(_row("fail", "rules run", f"{type(e).__name__}: {e}"))
        return rows

    # mutate, when there is one
    if has_mutate(cls):
        try:
            for i, (puzzle, level) in enumerate(levels):
                before = json.dumps(level)
                child = puzzle.mutate(level, random.Random(f"mutate:{i}"))
                if json.dumps(level) != before:
                    raise ValueError("mutate changed the level it was given: return a new level instead")
                if json.loads(json.dumps(child)) != child:
                    raise ValueError("a mutated level must survive a JSON round trip: use lists, dicts, strings and numbers")
                if puzzle.mutate(level, random.Random(f"mutate:{i}")) != child:
                    raise ValueError("the same seed gave two different changes: use only the rng that is passed in")
                state = cls(**puzzle.params).start(child)
                hash(state)
            rows.append(_row("ok", "mutate", f"{len(levels)} levels changed, originals left untouched"))
        except Exception as e:  # noqa: BLE001
            rows.append(_row("fail", "mutate", f"{type(e).__name__}: {e}"))
    elif cfg["pack"]["evolve"]:
        rows.append(_row("fail", "mutate", "pack.evolve is set but the puzzle has no mutate(level, rng) method"))

    # solvable in full, and `lost` tells the truth
    cap = cfg["grading"]["max_states"]
    solvable = complete = lied = 0
    biggest = 0
    for puzzle, level in levels:
        g = explore(_NoHints(puzzle), level, cap)
        biggest = max(biggest, len(g.states))
        if not g.complete:
            continue
        complete += 1
        solvable += g.dist[0] != DEAD
        puzzle.start(level)
        lied += sum(1 for i, s in enumerate(g.states) if g.dist[i] not in (DEAD, 0) and puzzle.lost(s))
    if lied:
        rows.append(_row("fail", "lost is honest", f"{lied} position(s) were called lost but can still be solved"))
    else:
        rows.append(_row("ok", "lost is honest", "no solvable position is called lost"))
    if complete == 0:
        rows.append(_row("fail", "fits the solver", f"every sample level has more than {cap:,} positions: make levels "
                         "smaller or raise grading.max_states"))
    else:
        status = "ok" if complete == len(levels) else "warn"
        rows.append(_row(status, "fits the solver", f"{complete} of {len(levels)} levels explored in full, largest "
                         f"{biggest:,} positions (limit {cap:,})"))
        rows.append(_row("ok" if solvable else "warn", "generator finds levels",
                         f"{solvable} of {complete} random levels can be solved"))

    # config
    bad = [f"params.{k}" for k in cfg["params"] if k not in cls.defaults]
    bad += [f"vary.{k}" for k in cfg["vary"] if k not in cls.defaults]
    bad += [f"limits.{k}" for k in cfg["limits"] if k not in KNOWN]
    bad += [f"bands.{k}" for k in cfg["bands"] if not (k.startswith("pack.") or k.startswith("level."))]
    if bad:
        rows.append(_row("fail", "config matches the puzzle", "unknown name(s): " + ", ".join(bad)))
    else:
        rows.append(_row("ok", "config matches the puzzle", f"{len(cfg['vary'])} varied parameter(s), "
                         f"{len(cfg['limits'])} limit(s), {len(cfg['bands'])} band(s)"))
    return rows
