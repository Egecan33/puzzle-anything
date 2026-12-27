"""The ``pz`` command."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from importlib import resources
from pathlib import Path
from typing import Any

from . import __version__
from .pack import (ConfigError, candidates, check_bands, evolve, grade_pack, load, load_levels, load_puzzle_class,
                   pack_metrics, pick, save_levels, tally, targets, to_entry)
from .report import band_text, fmt, render
from .verify import verify as run_verify

MARK = {"pass": "✓", "fail": "✕", "missing": "?", "ok": "✓", "warn": "!"}


def _table(rows: list[list[str]], head: list[str]) -> str:
    widths = [max(len(str(r[i])) for r in [head] + rows) for i in range(len(head))]
    line = lambda r: "  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip()
    return "\n".join([line(head), line(["-" * w for w in widths])] + [line(r) for r in rows])


def _band_rows(rows: list[dict[str, Any]]) -> str:
    return _table([[f"{MARK[r['status']]} {r['status']}", r["metric"], fmt(r["metric"], r["value"]),
                    band_text(r["metric"], r["low"], r["high"])] for r in rows], ["status", "metric", "measured", "band"])


def _level_rows(graded: list[dict[str, Any]], want: list[float]) -> str:
    body = []
    for i, g in enumerate(graded):
        if g["status"] != "ok":
            body.append([i + 1, f"{want[i]:g}", g["status"].replace("_", " "), "", "", "", "", ""])
        else:
            body.append([i + 1, f"{want[i]:g}", f"{g['difficulty']:g}", g["length"], f"{g['states']:,}",
                         f"{100 * g['traps']:.0f}%", f"{100 * g['clear.new']:.0f}%", f"{100 * g['clear.expert']:.0f}%"])
    return _table(body, ["level", "target", "difficulty", "moves", "positions", "dead ends", "new clears", "expert clears"])


def _tally_line(t: dict[str, int], kind: str = "random") -> str:
    share = lambda k: f"{100 * t[k] / t['tried']:.0f}%"
    return (f"{t['tried']:,} {kind} levels: {share('unsolvable')} unsolvable, {t['too_big']:,} too big to solve, "
            f"{t['duplicates']:,} duplicates, {t['outside_limits']:,} outside limits, {t['usable']:,} usable")


def _finish(cfg, cls, graded, a, t=None, evolved=None) -> int:
    want = targets(len(graded), cfg["pack"]["curve"])
    metrics = pack_metrics(cfg, graded)
    rows = check_bands(metrics, cfg["bands"])
    out_dir = Path(cfg["dir"]) / ".puzzle"
    out_dir.mkdir(exist_ok=True)
    result = {"title": cfg["title"], "seed": cfg["seed"], "metrics": metrics, "bands": rows, "generator": t, "evolved": evolved,
              "levels": [{k: v for k, v in g.items() if k not in ("key", "level", "family")} for g in graded]}
    (out_dir / "results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    report = Path(a.report) if a.report else out_dir / "report.html"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(render(cfg, cls, graded, metrics, rows, want, t, evolved), encoding="utf-8")
    failed = any(r["status"] != "pass" for r in rows)
    if a.json:
        print(json.dumps(result))
    else:
        print(_level_rows(graded, want) + "\n\n" + _band_rows(rows))
        print(f"\nresults  {out_dir / 'results.json'}\nreport   {report}")
        print("\nPack check failed." if failed else "\nAll checks pass.")
    return 1 if failed else 0


def cmd_init(a) -> int:
    dest = Path(a.dir)
    if (dest / "puzzle.json").exists():
        raise ConfigError(f"{dest}/puzzle.json already exists")
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("puzzle.py", "puzzle.json"):
        with resources.as_file(resources.files("puzzle_anything") / "templates" / name) as src:
            shutil.copy(src, dest / name)
    print(f"Created {dest}/puzzle.py and {dest}/puzzle.json\n\nNext:\n  pz verify {dest}\n  pz generate {dest}")
    return 0


def cmd_verify(a) -> int:
    rows = run_verify(load(a.dir))
    print(_table([[f"{MARK[r['status']]} {r['status']}", r["check"], r["detail"]] for r in rows], ["status", "check", "detail"]))
    return 1 if any(r["status"] == "fail" for r in rows) else 0


def cmd_generate(a) -> int:
    cfg = load(a.dir)
    if a.seed is not None:
        cfg["seed"] = a.seed
    if a.levels:
        cfg["pack"]["levels"] = a.levels
    if a.candidates:
        cfg["pack"]["candidates"] = a.candidates
    if a.evolve is not None:
        cfg["pack"]["evolve"] = a.evolve
    cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
    began = time.time()
    cands = candidates(cfg, cfg["pack"]["candidates"], a.workers)
    t = tally(cands, cfg["limits"])
    children = evolve(cfg, cands, cfg["pack"]["evolve"], a.workers) if cfg["pack"]["evolve"] else []
    evolved = tally(children, cfg["limits"], cands) if children else None
    chosen = pick(cands + children, cfg)
    save_levels(cfg, [to_entry(c) for c in chosen])
    if not a.json:
        print(f"{cfg['title']}: {_tally_line(t)}" + (f"\n  then {_tally_line(evolved, 'mutated')}" if evolved else "")
              + f" ({time.time() - began:.1f}s)\nWrote {len(chosen)} levels to {cfg['levels']}\n")
    return _finish(cfg, cls, chosen, a, t, evolved)


def cmd_check(a) -> int:
    cfg = load(a.dir)
    cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
    graded = grade_pack(cfg, load_levels(cfg), a.workers)
    if not a.json:
        print(f"{cfg['title']}: {len(graded)} levels solved again from {cfg['levels']}\n")
    return _finish(cfg, cls, graded, a)


def cmd_show(a) -> int:
    cfg = load(a.dir)
    cls = load_puzzle_class(cfg["puzzle"], cfg["class"])
    entries = load_levels(cfg)
    if not 1 <= a.level <= len(entries):
        raise ConfigError(f"level must be between 1 and {len(entries)}")
    g = grade_pack(cfg, [entries[a.level - 1]], 1)[0]
    puzzle = cls(**g["params"])
    state = puzzle.start(g["level"])
    print("\n".join(puzzle.render(state)))
    if g["status"] != "ok":
        print(f"\n{g['status'].replace('_', ' ')}")
        return 1
    print(f"\ndifficulty {g['difficulty']:g} · shortest solution {g['length']} moves · {g['states']:,} positions · "
          f"{100 * g['traps']:.0f}% dead ends")
    for n, move in enumerate(g["solution"], 1):
        state = puzzle.apply(state, move)
        print(f"\n{n}. {puzzle.describe(move)}" + ("\n" + "\n".join(puzzle.render(state)) if a.play else ""))
    return 0


def cmd_skill(a) -> int:
    skill = resources.files("puzzle_anything") / "skill"
    if not a.install:
        print((skill / "SKILL.md").read_text(encoding="utf-8"))
        return 0
    dest = Path(a.install) / ".claude" / "skills" / "puzzle-anything"
    dest.mkdir(parents=True, exist_ok=True)
    for f in sorted(skill.iterdir(), key=lambda f: f.name):
        if f.is_file() and f.name != "AGENTS_BLOCK.md":
            (dest / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"Installed {dest}/{f.name}")
    agents = Path(a.install) / "AGENTS.md"
    block = (skill / "AGENTS_BLOCK.md").read_text(encoding="utf-8")
    existing = agents.read_text(encoding="utf-8") if agents.exists() else ""
    if "puzzle-anything" not in existing:
        agents.write_text((existing.rstrip() + "\n\n" if existing else "") + block, encoding="utf-8")
        print(f"Added the Puzzle-Anything block to {agents}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pz", description="Puzzle-Anything: describe any puzzle, get levels that are "
                                "solvable, graded and ordered.")
    p.add_argument("--version", action="version", version=f"puzzle-anything {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create a starter puzzle project")
    s.add_argument("dir")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("verify", help="check that the model follows the rules of the interface")
    s.add_argument("dir", nargs="?", default=".")
    s.set_defaults(fn=cmd_verify)

    def common(s):
        s.add_argument("dir", nargs="?", default=".")
        s.add_argument("--report", metavar="FILE", help="where to write the HTML report")
        s.add_argument("--workers", type=int, help="processes to use (results do not depend on it)")
        s.add_argument("--json", action="store_true", help="print results as JSON")

    s = sub.add_parser("generate", help="generate levels, keep the solvable ones, fit them to the curve")
    common(s)
    s.add_argument("--levels", type=int, help="levels in the pack")
    s.add_argument("--candidates", type=int, help="random levels to try")
    s.add_argument("--evolve", type=int, help="mutated levels to try after the random ones (needs mutate)")
    s.add_argument("--seed", help="override the seed")
    s.set_defaults(fn=cmd_generate)

    s = sub.add_parser("check", help="solve every level in levels.json again and test the pack; exit 1 on failure")
    common(s)
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("show", help="print one level and its shortest solution")
    s.add_argument("dir", nargs="?", default=".")
    s.add_argument("level", type=int)
    s.add_argument("--play", action="store_true", help="print the board after every move")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("skill", help="print the coding-agent skill, or install it into a project")
    s.add_argument("--install", metavar="DIR", help="write .claude/skills/puzzle-anything and an AGENTS.md block")
    s.set_defaults(fn=cmd_skill)
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(a)
    except ConfigError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
