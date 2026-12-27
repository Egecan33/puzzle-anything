---
name: puzzle-anything
description: Generate, solve and grade puzzle levels. Use when the user wants levels for a puzzle game, asks whether a level is solvable or how hard it is, wants a difficulty curve, or has a level pack to check. Works for any single-player, turn-based puzzle whose rules can be written as moves on a position (crate pushing, tube sorting, sliding, pathing, switches).
---

# Puzzle-Anything

`pz` turns a short Python model of a puzzle's rules into a level pack in which every level is proven solvable, has a measured difficulty, and sits where the difficulty curve wants it. You write the model; the tool does the solving and the measuring. Never claim a level is solvable or hard from reading it: run the tool and quote its output.

## When it fits

- Single player, one move at a time, no hidden information, no randomness after the level starts.
- A level's reachable positions fit in memory (default limit 60,000; `pz verify` tells you).

If the game is versus or its numbers (damage, costs, drop rates) are the question, this is the wrong tool; say so.

## Workflow

1. **Install.** `pip install git+https://github.com/Egecan33/puzzle-anything` (Python 3.10+, no dependencies). Then `pz init levels/` to get a working starter (`puzzle.py`, `puzzle.json`).
2. **Read the rules.** Find the game's real rules in the code or design notes. Ask the user only for what the project does not answer.
3. **Write `puzzle.py`.** Subclass `Puzzle`:
   - `defaults`: every number that shapes a level (board size, piece counts).
   - `generate(rng)`: one random level as JSON-friendly data. Keep it naive: scatter pieces with `rng`. Do not try to guarantee solvability here.
   - `start(level)`: the opening position. Keep fixed parts (walls, goals) on `self`; put only what changes in the state.
   - `moves(state)`, `apply(state, move)`, `solved(state)`: the rules. States must be hashable (tuples, frozensets); `apply` returns a new state.
   - `render(state)`: rows of characters; `legend` maps characters to `wall`, `floor`, `player`, `piece`, `goal`, `done`, `hazard` or a number 1-8.
   - Optional `lost(state)`: obvious unwinnable positions, as a speed-up only. Optional `describe(move)`. Optional `mutate(level, rng)`: a copy of the level with one small random change (swap two cells, move one piece), needed for `pack.evolve`.
4. **Prove the model.** `pz verify levels/`. Fix every `fail` before going on. A `fits the solver` warning means levels are too large: shrink them or merge equivalent positions (sort interchangeable pieces in the state).
5. **Agree the curve with the user** and write it in `puzzle.json`:
   - `vary`: values each parameter may take per level, e.g. `"crates": [1, 2, 3]`.
   - `pack`: `levels`, `candidates` (random levels to try), `evolve` (mutated levels to try after the random ones, default 0), `curve` with `from`, `to`, `shape` (`ramp` or `sawtooth` with `period` and `drop` for breather levels).
   - `limits`: per-level `[low, high]` on `length`, `states`, `traps`, `difficulty`.
   - `bands`: pack tests, e.g. `"pack.curve_error.mean": [null, 3]`, `"level.1.clear.new": [0.6, null]`.
6. **Generate.** `pz generate levels/` writes `levels.json` and a report. Read the first line: it says how much of the random output was unsolvable. If it reports too few usable levels, raise `pack.candidates` or widen `vary`; if one end of the curve is missed, write `mutate` and set `pack.evolve` (start with as many as `candidates`); if it is still missed, add parameters that create harder levels.
7. **Check.** `pz check levels/` solves every level again from its data and exits 1 on failure. Run it after any hand edit to `levels.json` or to the rules, and add it to CI.
8. **Report back** with the tool's numbers: unsolvable share of random levels, curve error, hardest and easiest level, and the report path (`levels/.puzzle/report.html`). `pz show levels/ 12 --play` prints one level's solution.

## Reading the numbers

- `difficulty` (0-100): the share of moves a player must get right to clear the level half the time, with `grading.patience` wasted moves allowed (default 6). 0 means random tapping clears it.
- `length`: moves in the shortest solution (exact). `traps`: share of reachable positions with no way to win.
- `clear.new`, `clear.regular`, `clear.expert`: clear rates of players who get 60%, 80% and 95% of moves right.
- `pack.curve_error.mean` / `.max`: distance between measured difficulty and the curve. `pack.rank_order`: rank correlation between the curve's targets and measured difficulty, drops included, so it can be banded on a sawtooth; 1 when levels follow the curve's order exactly.
- `pack.unsolvable`, `pack.ungraded`, `pack.duplicates`, `pack.outside_limits` are always required to be 0.

## Level design

Settings and checks that decide whether a pack plays the way its curve says. Numbers and sources: [level-design.md](level-design.md), next to this file (also at https://github.com/Egecan33/puzzle-anything/blob/main/src/puzzle_anything/skill/level-design.md).

- **`grading.patience` is what the game forgives.** Lives: the mistakes a player can make and still clear (3 hearts, one lost per mistake: 2). Move limit: the spare moves, so each level's limit is `length + patience`. Keep lives, counters and clocks out of the state: positions with no lives left count as dead ends, which inflates `traps` and the state count.
- **When pieces only ever leave the board** (arrow, escape, tap-away), there are no dead ends and every legal move is right, so `difficulty` reads 0. Add a tap on a stuck piece as a move that leaves the position unchanged; the tool then counts it against patience.
- **One pack per section, one new element per section.** `vary` and the curve apply to a whole pack, so give each section its own folder (`pz init`), add one element to what the earlier sections use, and join the packs in the game. Start each section low on the curve (`curve.from`): its first levels teach the new element. Bands count levels within each pack: `level.1` is the pack's first level, not the game's. Commercial puzzles add an element about every 8 levels in one published teardown (level-design.md): say so when your sections are much longer.
- **A teaching level must need its element.** Grade it again with the element taken out (a copy of the level, or a switch in `puzzle.py`). If `length` and `difficulty` do not change, the element is decoration: use another level.
- **The simulated players know every rule from level 1.** A level that introduces an element is harder for people than its `difficulty` says. Check those levels on people's first attempts before the rest.
- **`difficulty` ranks levels; it is not a pass rate.** Turn it into one only with a fit to player data, tested on levels left out of the fit. Compare with people on first attempts only, give each clear rate an interval, and pool levels into blocks when testers are few.
- **The tool has no clock.** Treat a timer as a move budget: `T = r + t × (length + patience)`, where `t` is the seconds per move of slow players in a pilot and `r` the time to read the board. Count timeouts apart from other failures.

## Rules

- Difficulty is measured on simulated players, not on people. Say that when you report it.
- Do not edit `levels.json` to make a check pass; change the generator, the curve or the limits, and say which.
- Keep the model's rules identical to the game's. If you simplify one, tell the user which and why.
