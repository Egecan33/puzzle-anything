"""Config, level generation, the difficulty curve and the pack checks."""

from __future__ import annotations

import importlib.util
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from .puzzle import Puzzle
from .solve import GRADING, grade

TOP = {"title", "puzzle", "class", "seed", "params", "vary", "pack", "limits", "bands", "grading", "levels"}
PACK = {"levels": 20, "candidates": 400, "evolve": 0, "curve": {}}
#: Mutated levels graded before the parents are chosen again. Fixed, so results do not depend on the worker count.
ROUND = 100
#: Parents to choose from, nearest to the target first.
PARENTS = 8
CURVE = {"from": 10, "to": 80, "shape": "ramp", "period": 5, "drop": 15}
#: Checked even when ``bands`` does not mention them.
ALWAYS = {"pack.unsolvable": [0, 0], "pack.ungraded": [0, 0], "pack.duplicates": [0, 0], "pack.outside_limits": [0, 0]}


class ConfigError(Exception):
    pass


# ---- config -------------------------------------------------------------------


def _only(d: dict, allowed: set, where: str) -> None:
    extra = sorted(set(d) - allowed)
    if extra:
        raise ConfigError(f"{where}: unknown key(s) {extra}; allowed: {sorted(allowed)}")


def load(path: str | Path) -> dict[str, Any]:
    """Read ``puzzle.json`` (or the folder that holds it) and fill in defaults."""
    path = Path(path)
    if path.is_dir():
        path = path / "puzzle.json"
    if not path.exists():
        raise ConfigError(f"{path} not found: run `pz init <folder>` to create a project")
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path}: not valid JSON ({e})") from e
    _only(cfg, TOP, str(path))
    if "puzzle" not in cfg:
        raise ConfigError(f"{path}: \"puzzle\" must name the Python file with the rules")
    cfg["dir"] = str(path.parent.resolve())
    cfg["path"] = str(path.resolve())
    cfg["puzzle"] = str((path.parent / cfg["puzzle"]).resolve())
    cfg.setdefault("class", None)
    cfg.setdefault("title", path.parent.resolve().name)
    cfg.setdefault("seed", 1)
    cfg.setdefault("params", {})
    cfg.setdefault("vary", {})
    cfg["limits"] = {"length": [1, None], **cfg.get("limits", {})}  # a level that starts solved is not a level
    cfg.setdefault("bands", {})
    cfg["levels"] = str((path.parent / cfg.get("levels", "levels.json")).resolve())
    _only(cfg.get("grading", {}), set(GRADING), f"{path}: grading")
    cfg["grading"] = {**GRADING, **cfg.get("grading", {})}
    _only(cfg.get("pack", {}), set(PACK), f"{path}: pack")
    cfg["pack"] = {**PACK, **cfg.get("pack", {})}
    _only(cfg["pack"]["curve"], set(CURVE), f"{path}: pack.curve")
    cfg["pack"]["curve"] = {**CURVE, **cfg["pack"]["curve"]}
    if cfg["pack"]["curve"]["shape"] not in ("ramp", "sawtooth"):
        raise ConfigError(f"{path}: pack.curve.shape must be \"ramp\" or \"sawtooth\"")
    for name, choices in cfg["vary"].items():
        if not isinstance(choices, list) or not choices:
            raise ConfigError(f"{path}: vary.{name} must be a non-empty list of values to choose from")
    for where in ("limits", "bands"):
        for name, band in cfg[where].items():
            if not (isinstance(band, list) and len(band) == 2):
                raise ConfigError(f"{path}: {where}.{name} must be [low, high]; use null for an open side")
    return cfg


def load_puzzle_class(path: str, class_name: str | None = None) -> type[Puzzle]:
    name = "pz_model_" + str(abs(hash(path)))
    if name in sys.modules:
        module = sys.modules[name]
    else:
        if not Path(path).exists():
            raise ConfigError(f"{path} not found")
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            del sys.modules[name]
            raise
    found = [v for v in vars(module).values()
             if isinstance(v, type) and issubclass(v, Puzzle) and v is not Puzzle and v.__module__ == name]
    if class_name:
        found = [c for c in found if c.__name__ == class_name]
    if len(found) != 1:
        raise ConfigError(f"{path}: expected one Puzzle subclass, found {len(found)}"
                          + ("" if class_name else "; set \"class\" in puzzle.json to pick one"))
    return found[0]


# ---- curve --------------------------------------------------------------------


def targets(n: int, curve: dict[str, Any]) -> list[float]:
    """The difficulty each of ``n`` levels should have."""
    out = []
    for i in range(n):
        t = curve["from"] + (curve["to"] - curve["from"]) * (i / (n - 1) if n > 1 else 0)
        if curve["shape"] == "sawtooth" and i and i % curve["period"] == 0:
            t -= curve["drop"]  # a breather after each stretch
        out.append(round(max(0.0, min(100.0, t)), 1))
    return out


def in_band(value: float, band: list) -> bool:
    lo, hi = band
    return (lo is None or value >= lo) and (hi is None or value <= hi)


def within_limits(m: dict[str, Any], limits: dict[str, list]) -> bool:
    return all(name in m and in_band(m[name], band) for name, band in limits.items())


# ---- candidates ---------------------------------------------------------------


def _candidate(cls: type[Puzzle], cfg: dict[str, Any], i: int) -> dict[str, Any]:
    rng = random.Random(f"{cfg['seed']}:{i}")
    params = dict(cfg["params"])
    for name in sorted(cfg["vary"]):
        params[name] = rng.choice(cfg["vary"][name])
    puzzle = cls(**params)
    level = puzzle.generate(rng)
    m = grade(puzzle, level, cfg["grading"], seed=str(cfg["seed"]))
    return {"params": params, "level": level, "key": json.dumps(level, sort_keys=True), "family": i, **m}


def _chunk(job: tuple) -> list[dict[str, Any]]:
    cfg, start, stop = job
    cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
    return [_candidate(cls, cfg, i) for i in range(start, stop)]


def candidates(cfg: dict[str, Any], count: int, workers: int | None = None) -> list[dict[str, Any]]:
    """Generate and grade ``count`` random levels. The result does not depend on ``workers``."""
    workers = workers or min(8, os.cpu_count() or 1)
    if workers <= 1 or count < 16:
        return _chunk((cfg, 0, count))
    step = max(4, count // (workers * 4))
    jobs = [(cfg, a, min(count, a + step)) for a in range(0, count, step)]
    with ProcessPoolExecutor(workers) as pool:
        return [c for part in pool.map(_chunk, jobs) for c in part]


def _mutant(job: tuple) -> dict[str, Any]:
    cfg, parent, seed = job
    puzzle = load_puzzle_class(cfg["puzzle"], cfg["class"])(**parent["params"])
    level = puzzle.mutate(parent["level"], random.Random(seed))
    m = grade(puzzle, level, cfg["grading"], seed=str(cfg["seed"]))
    return {"params": parent["params"], "level": level, "key": json.dumps(level, sort_keys=True),
            "family": parent["family"], **m}


def has_mutate(cls: type[Puzzle]) -> bool:
    return cls.mutate is not Puzzle.mutate


def evolve(cfg: dict[str, Any], cands: list[dict[str, Any]], count: int, workers: int | None = None) -> list[dict[str, Any]]:
    """Mutate good levels towards the parts of the curve ``cands`` serves worst.

    Each round finds how far every slot of the pack is from its target, picks
    slots in proportion to that gap, and changes a level near the target. The
    children join the pool, so the next round can start from them. Stops early
    when every slot is on target. Does not depend on ``workers``.
    """
    if not has_mutate(load_puzzle_class(cfg["puzzle"], cfg["class"])):
        raise ConfigError("pack.evolve needs a mutate(level, rng) method on the puzzle: return a copy of the level "
                          "with one small change")
    workers = workers or min(8, os.cpu_count() or 1)
    want = targets(cfg["pack"]["levels"], cfg["pack"]["curve"])
    made: list[dict[str, Any]] = []
    pool = ProcessPoolExecutor(workers) if workers > 1 else None
    try:
        while len(made) < count:
            usable = _usable(cands + made, cfg["limits"])
            gaps = [abs(c["difficulty"] - t) for c, t in zip(pick(cands + made, cfg), want)]
            if not any(gaps):
                break
            parents: dict[int, list[dict[str, Any]]] = {}
            jobs = []
            for i in range(len(made), min(count, len(made) + ROUND)):
                rng = random.Random(f"{cfg['seed']}:evolve:{i}")
                slot = rng.choices(range(len(want)), weights=gaps)[0]
                if slot not in parents:
                    parents[slot] = _nearest_families(usable, want[slot], PARENTS)
                jobs.append((cfg, rng.choice(parents[slot]), f"{cfg['seed']}:mutate:{i}"))
            made += pool.map(_mutant, jobs, chunksize=4) if pool else map(_mutant, jobs)
    finally:
        if pool:
            pool.shutdown()
    return made


def _nearest_families(usable: list[dict[str, Any]], target: float, n: int) -> list[dict[str, Any]]:
    """The level nearest to ``target`` from each of the ``n`` nearest families."""
    out: dict[int, dict[str, Any]] = {}
    for c in sorted(usable, key=lambda c: (abs(c["difficulty"] - target), c["length"])):
        out.setdefault(c["family"], c)
        if len(out) == n:
            break
    return list(out.values())


def tally(cands: list[dict[str, Any]], limits: dict[str, list], earlier: list[dict[str, Any]] = ()) -> dict[str, int]:
    """What a generator actually produces. A level already in ``earlier`` counts as a duplicate."""
    seen: set[str] = {c["key"] for c in earlier}
    t = {"tried": len(cands), "unsolvable": 0, "too_big": 0, "outside_limits": 0, "duplicates": 0, "usable": 0}
    for c in cands:
        if c["status"] == "unsolvable":
            t["unsolvable"] += 1
        elif c["status"] == "too_big":
            t["too_big"] += 1
        elif c["key"] in seen:
            t["duplicates"] += 1
        elif not within_limits(c, limits):
            t["outside_limits"] += 1
        else:
            t["usable"] += 1
        seen.add(c["key"])
    return t


def _usable(cands: list[dict[str, Any]], limits: dict[str, list]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    pool = []
    for c in cands:
        if c["status"] == "ok" and c["key"] not in seen and within_limits(c, limits):
            pool.append(c)
        seen.add(c["key"])
    return pool


def pick(cands: list[dict[str, Any]], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Choose one usable level per slot, each as close to its target difficulty as possible.

    Levels mutated from the same random level look alike, so a pack takes at
    most one from each family.
    """
    pool = _usable(cands, cfg["limits"])
    want = targets(cfg["pack"]["levels"], cfg["pack"]["curve"])
    found = len({c["family"] for c in pool})
    if found < len(want):
        raise ConfigError(f"only {found} usable levels out of {len(cands)} tried, {len(want)} needed: "
                          "raise pack.candidates, loosen limits, or widen vary")
    chosen: dict[int, dict[str, Any]] = {}
    # Fill the extremes first: hard and easy levels are the scarce ones.
    mid = sum(want) / len(want)
    for slot in sorted(range(len(want)), key=lambda i: -abs(want[i] - mid)):
        best = min(pool, key=lambda c: (abs(c["difficulty"] - want[slot]), c["length"]))
        pool = [c for c in pool if c["family"] != best["family"]]
        chosen[slot] = best
    return [chosen[i] for i in range(len(want))]


def to_entry(c: dict[str, Any]) -> dict[str, Any]:
    """What is saved for one level: the data a game needs, plus what was measured."""
    return {"params": c["params"], "level": c["level"], "difficulty": c["difficulty"], "length": c["length"],
            "solution": c["solution"]}


def save_levels(cfg: dict[str, Any], entries: list[dict[str, Any]]) -> None:
    body = ",\n".join("    " + json.dumps(e, separators=(", ", ": ")) for e in entries)
    Path(cfg["levels"]).write_text('{\n  "puzzle": %s,\n  "levels": [\n%s\n  ]\n}\n' % (json.dumps(cfg["title"]), body),
                                   encoding="utf-8")


def load_levels(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    path = Path(cfg["levels"])
    if not path.exists():
        raise ConfigError(f"{path} not found: run `pz generate` first, or write your levels there by hand")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["levels"]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise ConfigError(f"{path}: expected {{\"levels\": [{{\"level\": ...}}, ...]}} ({e})") from e
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or "level" not in e:
            raise ConfigError(f"{path}: level {i + 1} has no \"level\" field")
    return entries


# ---- checking a pack ----------------------------------------------------------


def _grade_entry(job: tuple) -> dict[str, Any]:
    cfg, entry = job
    cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
    params = {**cfg["params"], **entry.get("params", {})}
    puzzle = cls(**params)
    m = grade(puzzle, entry["level"], cfg["grading"], seed=str(cfg["seed"]))
    return {"params": params, "level": entry["level"], "key": json.dumps(entry["level"], sort_keys=True), **m}


def grade_pack(cfg: dict[str, Any], entries: list[dict[str, Any]], workers: int | None = None) -> list[dict[str, Any]]:
    """Solve and measure every level again from its data; nothing stored is trusted."""
    workers = workers or min(8, os.cpu_count() or 1)
    jobs = [(cfg, e) for e in entries]
    if workers <= 1 or len(jobs) < 8:
        return [_grade_entry(j) for j in jobs]
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(_grade_entry, jobs, chunksize=max(1, len(jobs) // (workers * 2))))


def pack_metrics(cfg: dict[str, Any], graded: list[dict[str, Any]]) -> dict[str, float]:
    n = len(graded)
    curve = cfg["pack"]["curve"]
    want = targets(n, curve)
    ok = [(i, g) for i, g in enumerate(graded) if g["status"] == "ok"]
    keys = [g["key"] for g in graded]
    m: dict[str, float] = {
        "pack.levels": n,
        "pack.unsolvable": sum(g["status"] == "unsolvable" for g in graded),
        "pack.ungraded": sum(g["status"] == "too_big" for g in graded),
        "pack.duplicates": n - len(set(keys)),
        "pack.outside_limits": sum(not within_limits(g, cfg["limits"]) for _, g in ok),
    }
    if ok:
        errors = [abs(g["difficulty"] - want[i]) for i, g in ok]
        diffs = [g["difficulty"] for _, g in ok]
        m["pack.curve_error.mean"] = round(sum(errors) / len(errors), 2)
        m["pack.curve_error.max"] = round(max(errors), 1)
        m["pack.difficulty.first"] = diffs[0]
        m["pack.difficulty.last"] = diffs[-1]
        m["pack.difficulty.min"] = min(diffs)
        m["pack.difficulty.max"] = max(diffs)
        m["pack.length.mean"] = round(sum(g["length"] for _, g in ok) / len(ok), 2)
        m["pack.biggest_jump"] = round(max([b - a for a, b in zip(diffs, diffs[1:])] or [0.0]), 1)
        m["pack.rank_order"] = round(rank_correlation([want[i] for i, _ in ok], diffs), 3)
    for i, g in ok:
        for name in ("difficulty", "length", "traps", "clear.new", "clear.regular", "clear.expert"):
            m[f"level.{i + 1}.{name}"] = g[name]
    return m


def rank_correlation(a: list[float], b: list[float]) -> float:
    """Spearman's rho: 1 when the levels get harder exactly in the order the curve asks."""
    def ranks(xs: list[float]) -> list[float]:
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        r = [0.0] * len(xs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r

    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    if va == 0 or vb == 0:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (va * vb) ** 0.5


def check_bands(metrics: dict[str, float], bands: dict[str, list]) -> list[dict[str, Any]]:
    rows = []
    for name, (lo, hi) in {**ALWAYS, **bands}.items():
        if name not in metrics:
            rows.append({"metric": name, "status": "missing", "value": None, "low": lo, "high": hi})
        else:
            v = metrics[name]
            rows.append({"metric": name, "status": "pass" if in_band(v, [lo, hi]) else "fail", "value": v, "low": lo, "high": hi})
    return rows
