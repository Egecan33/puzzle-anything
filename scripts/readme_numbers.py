"""Regenerate the measured tables in README.md from real runs.

    python scripts/readme_numbers.py            # rewrite the tables
    python scripts/readme_numbers.py --check    # exit 1 if README or a shipped pack is out of date

Numbers in the README are never typed by hand. For each example this script
generates the random levels again, takes the first ones as "what a random
generator ships", rebuilds the pack, and writes what it measured between the
marker comments. It also confirms that the shipped levels.json is exactly
what `pz generate` produces.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from puzzle_anything.pack import candidates, evolve, load, load_levels, pack_metrics, pick, tally, to_entry  # noqa: E402
from puzzle_anything.report import fmt  # noqa: E402

EXAMPLES = ["crate-cellar", "crate-cellar-hard", "paint-pour", "sliding-tiles"]
ROWS = [("pack.unsolvable", "Unsolvable levels"), ("pack.curve_error.mean", "Mean distance from the curve"),
        ("pack.curve_error.max", "Worst distance from the curve"), ("pack.rank_order", "Rank order (1 = always in order)")]


def same_as_shipped(cfg: dict, chosen: list[dict]) -> bool:
    stored = [{k: e[k] for k in ("params", "level")} for e in load_levels(cfg)]
    fresh = [{k: to_entry(c)[k] for k in ("params", "level")} for c in chosen]
    return stored == fresh


def evolve_table(cfg: dict) -> tuple[str, bool]:
    """The same number of tries spent two ways: all random, or random first and then mutated."""
    first, extra = cfg["pack"]["candidates"], cfg["pack"]["evolve"]
    cands = candidates(cfg, first + extra)  # the first `first` of these are what `pz generate` starts from
    start = cands[:first]
    children = evolve(cfg, start, extra)
    chosen = pick(start + children, cfg)
    a, b = pack_metrics(cfg, pick(cands, cfg)), pack_metrics(cfg, chosen)
    lines = [f"| {cfg['pack']['levels']} levels, {first + extra:,} tries | All random | {first:,} random, then {extra:,} mutated |",
             "| --- | --- | --- |"]
    for key, label in [("pack.curve_error.mean", "Mean distance from the curve"),
                       ("pack.curve_error.max", "Worst distance from the curve"),
                       ("pack.difficulty.max", "Hardest level in the pack")]:
        lines.append(f"| {label} | {fmt(key, a[key])} | {fmt(key, b[key])} |")
    rest, bred = tally(cands[first:], cfg["limits"], start), tally(children, cfg["limits"], start)
    share = lambda t: f"{100 * t['usable'] / t['tried']:.0f}%"
    lines.append(f"| Usable levels in the last {extra:,} tries | {share(rest)} | {share(bred)} |")
    lines += ["", f"Target curve {cfg['pack']['curve']['from']:g} to {cfg['pack']['curve']['to']:g}, seed {cfg['seed']}."]
    return "\n".join(lines), same_as_shipped(cfg, chosen)


def table(name: str) -> tuple[str, bool]:
    cfg = load(ROOT / "examples" / name)
    if cfg["pack"]["evolve"]:
        return evolve_table(cfg)
    n = cfg["pack"]["levels"]
    cands = candidates(cfg, cfg["pack"]["candidates"])
    raw = pack_metrics(cfg, cands[:n])
    chosen = pick(cands, cfg)
    made = pack_metrics(cfg, chosen)
    t = tally(cands, cfg["limits"])
    lines = [f"| {n} levels | Random, as generated | After `pz generate` |", "| --- | --- | --- |"]
    solvable = n - raw["pack.unsolvable"] - raw["pack.ungraded"]
    for key, label in ROWS:
        before = "–" if key == "pack.rank_order" and solvable < 5 else fmt(key, raw.get(key))  # too few levels to rank
        lines.append(f"| {label} | {before} | {fmt(key, made.get(key))} |")
    lines.append(f"| Difficulty, first to last level | {fmt('', raw.get('pack.difficulty.first'))} to "
                 f"{fmt('', raw.get('pack.difficulty.last'))} | {fmt('', made['pack.difficulty.first'])} to "
                 f"{fmt('', made['pack.difficulty.last'])} |")
    lines.append("")
    lines.append(f"{t['tried']:,} random levels tried, seed {cfg['seed']}: {t['unsolvable']:,} unsolvable "
                 f"({100 * t['unsolvable'] / t['tried']:.0f}%), {t['duplicates']:,} duplicates, "
                 f"{t['outside_limits']:,} outside limits, {t['usable']:,} usable.")
    return "\n".join(lines), same_as_shipped(cfg, chosen)


def main() -> int:
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    stale = []
    for name in EXAMPLES:
        start, end = f"<!-- numbers:{name} -->", f"<!-- /numbers:{name} -->"
        if start not in text or end not in text:
            print(f"README.md is missing the markers for {name}", file=sys.stderr)
            return 2
        body, same = table(name)
        if not same:
            stale.append(name)
        head, rest = text.split(start, 1)
        _, tail = rest.split(end, 1)
        text = f"{head}{start}\n{body}\n{end}{tail}"
    if stale:
        print("levels.json differs from a fresh `pz generate` in: " + ", ".join(stale), file=sys.stderr)
        return 1
    if "--check" in sys.argv:
        if text != readme.read_text(encoding="utf-8"):
            print("README.md tables are out of date: run python scripts/readme_numbers.py", file=sys.stderr)
            return 1
        print("README.md tables and shipped packs match a fresh run.")
        return 0
    readme.write_text(text, encoding="utf-8")
    print("README.md tables rewritten.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
