"""Explore a level completely, then measure it.

The solver walks every position reachable from the start (breadth first), so
the answers are exact: the shortest solution really is the shortest, and a
dead end really cannot be recovered from. Difficulty is then measured by
letting simulated players of known skill attempt the level on that map.
"""

from __future__ import annotations

import random
from collections import deque
from typing import Any

from .puzzle import Puzzle

DEAD = -1
#: Share of moves each named player gets right.
PLAYERS = {"new": 0.6, "regular": 0.8, "expert": 0.95}
GRADING = {"patience": 6, "trials": 200, "max_states": 60000}


class Graph:
    """Every reachable position of one level, numbered from 0 (the start)."""

    __slots__ = ("states", "moves", "nxt", "dist", "best", "complete")

    def __init__(self) -> None:
        self.states: list[Any] = []
        self.moves: list[list[Any]] = []   # moves[i][k] leads to nxt[i][k]
        self.nxt: list[list[int]] = []
        self.dist: list[int] = []          # moves to the nearest solved position, DEAD if none
        self.best: list[int] = []          # index into nxt[i] of a move on a shortest solution
        self.complete = True


def explore(puzzle: Puzzle, level: Any, max_states: int = GRADING["max_states"]) -> Graph:
    """Build the full state graph, or stop with ``complete = False`` at ``max_states``."""
    g = Graph()
    start = puzzle.start(level)
    index = {start: 0}
    g.states.append(start)
    solved: list[int] = []
    queue = deque([0])
    while queue:
        i = queue.popleft()
        state = g.states[i]
        if puzzle.solved(state):
            solved.append(i)
            g.moves.append([])
            g.nxt.append([])
            continue
        if puzzle.lost(state):
            g.moves.append([])
            g.nxt.append([])
            continue
        mv = list(puzzle.moves(state))
        out = []
        for m in mv:
            s2 = puzzle.apply(state, m)
            j = index.get(s2)
            if j is None:
                j = len(g.states)
                if j >= max_states:
                    g.complete = False
                    return g
                index[s2] = j
                g.states.append(s2)
                queue.append(j)
            out.append(j)
        g.moves.append(mv)
        g.nxt.append(out)
    # Walk backwards from the solved positions: whatever is not reached is a dead end.
    n = len(g.states)
    back: list[list[int]] = [[] for _ in range(n)]
    for i, out in enumerate(g.nxt):
        for j in out:
            back[j].append(i)
    g.dist = [DEAD] * n
    queue = deque(solved)
    for i in solved:
        g.dist[i] = 0
    while queue:
        j = queue.popleft()
        for i in back[j]:
            if g.dist[i] == DEAD:
                g.dist[i] = g.dist[j] + 1
                queue.append(i)
    g.best = [0] * n
    for i, out in enumerate(g.nxt):
        if g.dist[i] > 0:
            g.best[i] = min(range(len(out)), key=lambda k: g.dist[out[k]] if g.dist[out[k]] != DEAD else n + 1)
    return g


def solution(g: Graph) -> list[Any]:
    """One shortest solution, as the list of moves."""
    out, i = [], 0
    while g.dist[i] > 0:
        k = g.best[i]
        out.append(g.moves[i][k])
        i = g.nxt[i][k]
    return out


def clear_rate(g: Graph, skill: float, patience: int, trials: int, seed: str = "") -> float:
    """How often a player who picks a right move ``skill`` of the time clears the level.

    A right move is one on a shortest solution; otherwise the player moves at
    random. The attempt fails on entering a dead end or after wasting more
    than ``patience`` moves. Every trial draws the same random numbers at
    every skill level, so a higher skill never scores lower by chance.
    """
    if g.dist[0] == 0:
        return 1.0
    budget = g.dist[0] + patience
    wins = 0
    for t in range(trials):
        rnd = random.Random(f"{seed}:{t}").random
        cur = 0
        for left in range(budget, 0, -1):
            out = g.nxt[cur]
            a, b = rnd(), rnd()
            cur = out[g.best[cur]] if a < skill else out[int(b * len(out))]
            d = g.dist[cur]
            if d == 0:
                wins += 1
                break
            if d == DEAD or d >= left:
                break
    return wins / trials


def difficulty(g: Graph, patience: int, trials: int, seed: str = "") -> float:
    """0-100: the share of moves a player must get right to clear the level half the time."""
    if g.dist[0] == 0 or clear_rate(g, 0.0, patience, trials, seed) >= 0.5:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(10):
        mid = (lo + hi) / 2
        if clear_rate(g, mid, patience, trials, seed) >= 0.5:
            hi = mid
        else:
            lo = mid
    return round(100 * hi, 1)


def grade(puzzle: Puzzle, level: Any, grading: dict[str, Any] | None = None, seed: str = "",
          with_solution: bool = True) -> dict[str, Any]:
    """Everything the tool knows about one level.

    ``status`` is ``ok``, ``unsolvable`` or ``too_big`` (more positions than
    ``max_states``, so no exact answer).
    """
    opt = {**GRADING, **(grading or {})}
    g = explore(puzzle, level, opt["max_states"])
    n = len(g.states)
    if not g.complete:
        return {"status": "too_big", "states": n}
    if g.dist[0] == DEAD:
        return {"status": "unsolvable", "states": n}
    open_states = [i for i in range(n) if g.dist[i] != 0]
    dead = sum(1 for i in open_states if g.dist[i] == DEAD)
    live = [i for i in open_states if g.dist[i] != DEAD]
    # Positions on some shortest solution, and how many of their moves stay on one.
    on_path, paths = {0}, {0: 1}
    order = deque([0])
    forced = 0
    while order:
        i = order.popleft()
        good = [j for j in g.nxt[i] if g.dist[j] == g.dist[i] - 1]
        forced += len(set(good)) == 1 and len(set(g.nxt[i])) > 1
        for j in set(good):
            paths[j] = paths.get(j, 0) + paths[i]
            if j not in on_path and g.dist[j] > 0:
                on_path.add(j)
                order.append(j)
    out = {
        "status": "ok",
        "length": g.dist[0],
        "states": n,
        "traps": round(dead / len(open_states), 4) if open_states else 0.0,
        "branching": round(sum(len(g.nxt[i]) for i in live) / len(live), 2) if live else 0.0,
        "shortest_solutions": min(sum(paths[i] for i in paths if g.dist[i] == 0), 10**6),
        "only_moves": forced,
        "difficulty": difficulty(g, opt["patience"], opt["trials"], seed),
    }
    for name, skill in PLAYERS.items():
        out[f"clear.{name}"] = clear_rate(g, skill, opt["patience"], opt["trials"], seed)
    if with_solution:
        out["solution"] = solution(g)
    return out
