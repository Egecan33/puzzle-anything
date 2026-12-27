import json
import math
import random
import re
from collections import deque
from importlib import resources
from pathlib import Path

import pytest

from puzzle_anything import Puzzle
from puzzle_anything.cli import main
from puzzle_anything.pack import (ConfigError, candidates, check_bands, evolve, grade_pack, load, load_levels,
                                  load_puzzle_class, pack_metrics, pick, rank_correlation, tally, targets)
from puzzle_anything.solve import DEAD, clear_rate, difficulty, explore, grade, solution
from puzzle_anything.verify import verify

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ["crate-cellar", "paint-pour", "sliding-tiles"]


def model(name):
    cfg = load(ROOT / "examples" / name)
    return cfg, load_puzzle_class(cfg["puzzle"], cfg["class"])


# ---- a tiny puzzle with known answers ----------------------------------------


class Corridor(Puzzle):
    """Walk right along a corridor of `length` cells; stepping into the pit at `pit` is final."""

    defaults = {"length": 5, "pit": 0}

    def generate(self, rng):
        return {"length": self.params["length"]}

    def start(self, level):
        self.end = level["length"]
        return 0

    def moves(self, state):
        if state == -1:
            return []
        return ["right", "left"] + (["jump"] if self.params["pit"] and state == self.params["pit"] else [])

    def apply(self, state, move):
        if move == "jump":
            return -1
        return max(0, state + (1 if move == "right" else -1))

    def solved(self, state):
        return state == self.end


def test_explore_finds_the_shortest_solution_and_the_dead_end():
    p = Corridor(length=5, pit=2)
    g = explore(p, p.generate(None))
    assert g.complete and g.dist[0] == 5
    assert solution(g) == ["right"] * 5
    assert g.dist[g.states.index(-1)] == DEAD
    m = grade(p, {"length": 5})
    assert m["status"] == "ok" and m["length"] == 5 and m["states"] == 7
    assert m["traps"] == pytest.approx(1 / 6, abs=1e-3)


def test_unsolvable_and_too_big_are_reported():
    class Stuck(Corridor):
        def apply(self, state, move):
            return min(self.end, super().apply(state, move))

        def solved(self, state):
            return False

    assert grade(Stuck(length=4), {"length": 4})["status"] == "unsolvable"
    assert grade(Corridor(length=500), {"length": 500}, {"max_states": 50})["status"] == "too_big"


def test_skill_never_hurts_and_perfect_play_always_clears():
    p = Corridor(length=8, pit=3)
    g = explore(p, {"length": 8})
    rates = [clear_rate(g, s / 10, 6, 200, "t") for s in range(11)]
    assert rates == sorted(rates) and rates[-1] == 1.0 and rates[0] < 0.2


def test_difficulty_grows_with_length_and_traps():
    def d(length, pit=0):
        p = Corridor(length=length, pit=pit)
        return difficulty(explore(p, {"length": length}), 6, 200, "t")

    assert d(1) == 0.0
    assert d(4) < d(10) < d(30)
    assert d(10, pit=5) > d(10)
    assert 0 <= d(30) <= 100


def test_grading_is_repeatable():
    cfg, cls = model("crate-cellar")
    level = load_levels(cfg)[10]
    a = grade(cls(**level["params"]), level["level"], cfg["grading"], "7")
    b = grade(cls(**level["params"]), level["level"], cfg["grading"], "7")
    assert a == b


# ---- known answers: the 8-puzzle ---------------------------------------------


def test_eight_puzzle_matches_the_known_mathematics():
    cfg, cls = model("sliding-tiles")
    p = cls()
    # Walk the whole space outward from the solved position.
    depth = {cls.GOAL: 0}
    queue = deque([cls.GOAL])
    while queue:
        s = queue.popleft()
        for m in p.moves(s):
            t = p.apply(s, m)
            if t not in depth:
                depth[t] = depth[s] + 1
                queue.append(t)
    assert len(depth) == math.factorial(9) // 2          # half of all arrangements can be reached
    deepest = [s for s, d in depth.items() if d == 31]
    assert max(depth.values()) == 31 and len(deepest) == 2  # no position needs more than 31 moves; two need all 31
    m = grade(p, {"tiles": list(deepest[0])}, cfg["grading"])
    assert m["status"] == "ok" and m["length"] == 31
    # The solver's verdict agrees with the parity rule on random shuffles.
    rng = random.Random(3)
    for _ in range(12):
        tiles = list(cls.GOAL)
        rng.shuffle(tiles)
        flat = [t for t in tiles if t]
        inversions = sum(a > b for i, a in enumerate(flat) for b in flat[i + 1:])
        status = grade(p, {"tiles": tiles}, cfg["grading"], with_solution=False)["status"]
        assert (status == "ok") == (inversions % 2 == 0)
        if status == "ok":
            assert grade(p, {"tiles": tiles}, cfg["grading"])["length"] == depth[tuple(tiles)]


# ---- the pack -----------------------------------------------------------------


def test_targets_ramp_and_sawtooth():
    assert targets(5, {"from": 0, "to": 80, "shape": "ramp", "period": 5, "drop": 15}) == [0, 20, 40, 60, 80]
    saw = targets(7, {"from": 10, "to": 70, "shape": "sawtooth", "period": 3, "drop": 15})
    assert saw[3] == 25 and saw[6] == 55 and saw[1] == 20


def test_rank_correlation():
    assert rank_correlation([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1)
    assert rank_correlation([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1)
    assert rank_correlation([1, 2, 3], [5, 5, 5]) == 0


def test_candidates_do_not_depend_on_workers():
    cfg, _ = model("paint-pour")
    assert candidates(cfg, 48, workers=1) == candidates(cfg, 48, workers=3)


def test_pick_gives_a_solvable_unique_pack_on_the_curve():
    cfg, cls = model("crate-cellar")
    cfg["pack"].update(levels=8, candidates=900)
    cands = candidates(cfg, 900)
    t = tally(cands, cfg["limits"])
    assert t["unsolvable"] > t["usable"] > 8 and sum(t.values()) == 2 * t["tried"]
    chosen = pick(cands, cfg)
    m = pack_metrics(cfg, chosen)
    assert m["pack.unsolvable"] == 0 and m["pack.duplicates"] == 0 and m["pack.curve_error.mean"] < 5
    for c in chosen:  # every stored solution really solves its level
        p = cls(**c["params"])
        s = p.start(c["level"])
        for move in c["solution"]:
            assert move in p.moves(s)
            s = p.apply(s, move)
        assert p.solved(s) and len(c["solution"]) == c["length"]


def test_pick_says_when_there_are_too_few_levels():
    cfg, _ = model("crate-cellar")
    cfg["pack"]["levels"] = 50
    with pytest.raises(ConfigError, match="usable levels"):
        pick(candidates(cfg, 60), cfg)


def test_raw_random_pack_fails_the_checks():
    cfg, _ = model("crate-cellar")
    raw = candidates(cfg, cfg["pack"]["levels"])
    rows = {r["metric"]: r for r in check_bands(pack_metrics(cfg, raw), cfg["bands"])}
    assert rows["pack.unsolvable"]["status"] == "fail"


def test_bands_and_missing_metric():
    rows = check_bands({"pack.unsolvable": 0, "pack.ungraded": 0, "pack.duplicates": 1, "pack.outside_limits": 0, "x": 5},
                       {"x": [None, 4], "nope": [0, 1]})
    status = {r["metric"]: r["status"] for r in rows}
    assert status == {"pack.unsolvable": "pass", "pack.ungraded": "pass", "pack.duplicates": "fail",
                      "pack.outside_limits": "pass", "x": "fail", "nope": "missing"}


# ---- config and verify ----------------------------------------------------------


def write_project(tmp_path, puzzle_src, config=None):
    (tmp_path / "puzzle.py").write_text(puzzle_src)
    (tmp_path / "puzzle.json").write_text(json.dumps({"puzzle": "puzzle.py", **(config or {})}))
    return tmp_path


GOOD = '''
from puzzle_anything import Puzzle
class Line(Puzzle):
    defaults = {"length": 4}
    def generate(self, rng):
        return {"length": self.params["length"], "start": rng.randint(0, 2)}
    def start(self, level):
        self.end = level["length"]
        return level["start"]
    def moves(self, state):
        return ["right", "left"]
    def apply(self, state, move):
        return max(0, state + (1 if move == "right" else -1))
    def solved(self, state):
        return state == self.end
'''


def test_config_errors_are_plain(tmp_path):
    with pytest.raises(ConfigError, match="pz init"):
        load(tmp_path)
    write_project(tmp_path, GOOD, {"pak": {}})
    with pytest.raises(ConfigError, match="unknown key"):
        load(tmp_path)
    write_project(tmp_path, GOOD, {"vary": {"length": 4}})
    with pytest.raises(ConfigError, match="non-empty list"):
        load(tmp_path)
    write_project(tmp_path, GOOD, {"pack": {"curve": {"shape": "wavy"}}})
    with pytest.raises(ConfigError, match="ramp"):
        load(tmp_path)


def test_verify_passes_a_sound_model(tmp_path):
    rows = verify(load(write_project(tmp_path, GOOD)))
    assert all(r["status"] == "ok" for r in rows), rows


@pytest.mark.parametrize("old,new,check", [
    ('rng.randint(0, 2)', '__import__("random").randint(0, 2)', "generator"),
    ('return max(0, state + (1 if move == "right" else -1))', 'return None', "rules run"),
    ('return {"length": self.params["length"], "start": rng.randint(0, 2)}', 'return {"length": (1, 2), "start": 0}', "generator"),
    ('    def solved(self, state):', '    def lost(self, state):\n        return state == 1\n    def solved(self, state):', "lost is honest"),
])
def test_verify_catches_broken_models(tmp_path, old, new, check):
    assert old in GOOD
    rows = verify(load(write_project(tmp_path, GOOD.replace(old, new))))
    failed = [r["check"] for r in rows if r["status"] == "fail"]
    assert failed == [check], rows


def test_verify_flags_unknown_names(tmp_path):
    rows = verify(load(write_project(tmp_path, GOOD, {"vary": {"lenght": [3]}})))
    assert rows[0]["status"] == "fail" or rows[-1]["status"] == "fail"


# ---- evolving harder levels ------------------------------------------------------


STRETCH = GOOD + """
    def mutate(self, level, rng):
        return {**level, "length": max(3, level["length"] + rng.choice([-1, 2, 4]))}
"""
STEEP = {"seed": 5, "vary": {"length": [3, 4, 5, 6, 7, 8]},
         "pack": {"levels": 4, "candidates": 40, "evolve": 120, "curve": {"from": 0, "to": 65}}}


def test_evolve_reaches_a_target_the_generator_cannot(tmp_path):
    cfg = load(write_project(tmp_path, STRETCH, STEEP))
    cands = candidates(cfg, 40, workers=1)
    children = evolve(cfg, cands, 120, workers=1)
    before = pack_metrics(cfg, pick(cands, cfg))
    after = pack_metrics(cfg, pick(cands + children, cfg))
    assert before["pack.curve_error.max"] > 15
    assert after["pack.curve_error.max"] < 5


def test_evolve_does_not_depend_on_workers(tmp_path):
    cfg = load(write_project(tmp_path, STRETCH, STEEP))
    cands = candidates(cfg, 40, workers=1)
    assert evolve(cfg, cands, 110, workers=1) == evolve(cfg, cands, 110, workers=3)


def test_a_pack_holds_one_level_per_family(tmp_path):
    cfg = load(write_project(tmp_path, STRETCH, STEEP))
    cands = candidates(cfg, 40, workers=1)
    children = evolve(cfg, cands, 120, workers=1)
    assert len({c["family"] for c in children}) < len(children)
    families = [c["family"] for c in pick(cands + children, cfg)]
    assert len(set(families)) == len(families)


def test_evolve_needs_mutate(tmp_path):
    cfg = load(write_project(tmp_path, GOOD, STEEP))
    with pytest.raises(ConfigError, match="mutate"):
        evolve(cfg, candidates(cfg, 40, workers=1), 10, workers=1)
    failed = [r for r in verify(cfg) if r["status"] == "fail"]
    assert [r["check"] for r in failed] == ["mutate"]


@pytest.mark.parametrize("body,message", [
    ('level["length"] += 1\n        return dict(level)', "changed the level it was given"),
    ('return {**level, "length": __import__("random").randint(3, 10**6)}', "same seed"),
    ('return {**level, "tags": (1, 2)}', "JSON"),
    ('return {"start": 0}', "KeyError"),
])
def test_verify_catches_a_broken_mutate(tmp_path, body, message):
    src = GOOD + "\n    def mutate(self, level, rng):\n        " + body + "\n"
    failed = [r for r in verify(load(write_project(tmp_path, src))) if r["status"] == "fail"]
    assert [r["check"] for r in failed] == ["mutate"] and message in failed[0]["detail"]


def test_verify_accepts_a_sound_mutate(tmp_path):
    rows = {r["check"]: r["status"] for r in verify(load(write_project(tmp_path, STRETCH, STEEP)))}
    assert rows["mutate"] == "ok" and "fail" not in rows.values()


def test_cli_generate_reports_the_evolved_levels(tmp_path, capsys):
    proj = write_project(tmp_path, STRETCH, {**STEEP, "pack": {**STEEP["pack"], "evolve": 0}})
    assert main(["generate", str(proj), "--workers", "1"]) == 0
    assert "mutated levels" not in capsys.readouterr().out
    assert main(["generate", str(proj), "--workers", "1", "--evolve", "60"]) == 0
    assert "60 mutated levels" in capsys.readouterr().out
    assert "60 mutated" in (proj / ".puzzle" / "report.html").read_text()


# ---- the command line ----------------------------------------------------------


def test_cli_init_verify_generate_check_show(tmp_path, capsys):
    proj = tmp_path / "game"
    assert main(["init", str(proj)]) == 0
    assert main(["init", str(proj)]) == 2
    assert main(["verify", str(proj)]) == 0
    assert main(["generate", str(proj), "--candidates", "600", "--levels", "6"]) == 0
    out = capsys.readouterr().out
    assert "unsolvable" in out and "All checks pass." in out
    assert (proj / ".puzzle" / "report.html").read_text().startswith("<!doctype html>")
    assert main(["check", str(proj), "--json"]) in (0, 1)  # the config asks for 15 levels; 6 were made
    data = json.loads(capsys.readouterr().out)
    assert data["metrics"]["pack.unsolvable"] == 0 and len(data["levels"]) == 6
    assert main(["show", str(proj), "3", "--play"]) == 0
    assert "shortest solution" in capsys.readouterr().out
    assert main(["show", str(proj), "99"]) == 2


def test_check_fails_on_a_broken_pack(tmp_path, capsys):
    proj = tmp_path / "game"
    main(["init", str(proj)])
    main(["generate", str(proj), "--candidates", "600", "--levels", "6"])
    pack = json.loads((proj / "levels.json").read_text())
    pack["levels"][2] = dict(pack["levels"][1])                       # a duplicate
    pack["levels"][4]["level"]["rows"] = [                               # the exit walled in
        "#######", "#@#####", "#######", "#####E#", "#######", "#######", "#######"]
    (proj / "levels.json").write_text(json.dumps(pack))
    capsys.readouterr()
    assert main(["check", str(proj)]) == 1
    out = capsys.readouterr().out
    assert "✕ fail  pack.unsolvable" in out and "✕ fail  pack.duplicates" in out and "Pack check failed." in out


def test_skill_install(tmp_path, capsys):
    assert main(["skill"]) == 0
    assert capsys.readouterr().out.startswith("---\nname: puzzle-anything")
    assert main(["skill", "--install", str(tmp_path)]) == 0
    assert (tmp_path / ".claude/skills/puzzle-anything/SKILL.md").exists()
    main(["skill", "--install", str(tmp_path)])
    assert (tmp_path / "AGENTS.md").read_text().count("## Puzzle levels") == 1


def test_skill_install_brings_every_file_skill_md_links_to(tmp_path):
    assert main(["skill", "--install", str(tmp_path)]) == 0
    dest = tmp_path / ".claude/skills/puzzle-anything"
    links = re.findall(r"\]\(([\w-]+\.md)\)", (dest / "SKILL.md").read_text(encoding="utf-8"))
    assert "level-design.md" in links
    shipped = resources.files("puzzle_anything") / "skill"
    for linked in links:
        assert (dest / linked).exists(), f"SKILL.md links to {linked}, which was not installed"
        assert (dest / linked).read_text(encoding="utf-8") == (shipped / linked).read_text(encoding="utf-8")
    assert not (dest / "AGENTS_BLOCK.md").exists()


# ---- the shipped examples ------------------------------------------------------


@pytest.mark.parametrize("name", ["crate-cellar", "paint-pour"])
def test_example_model_is_sound(name):
    rows = verify(load(ROOT / "examples" / name), samples=12)
    assert not [r for r in rows if r["status"] == "fail"], rows


@pytest.mark.parametrize("name", ["crate-cellar", "crate-cellar-hard", "paint-pour"])
def test_shipped_pack_passes_its_own_checks(name):
    cfg, _ = model(name)
    graded = grade_pack(cfg, load_levels(cfg), workers=1)
    rows = check_bands(pack_metrics(cfg, graded), cfg["bands"])
    assert all(r["status"] == "pass" for r in rows), rows


@pytest.mark.parametrize("name", ["crate-cellar", "paint-pour"])
def test_solver_agrees_with_an_independent_search(name):
    """Shortest-solution lengths, checked by a separate breadth-first search written here."""
    cfg, cls = model(name)
    for entry in load_levels(cfg)[:6]:
        p = cls(**entry["params"])
        start = p.start(entry["level"])
        seen, frontier, steps = {start}, [start], 0
        while not any(p.solved(s) for s in frontier):
            nxt = []
            for s in frontier:
                for m in p.moves(s):
                    t = p.apply(s, m)
                    if t not in seen:
                        seen.add(t)
                        nxt.append(t)
            frontier, steps = nxt, steps + 1
            assert frontier
        assert steps == entry["length"]
