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
- `pack.curve_error.mean` / `.max`: distance between measured difficulty and the curve. `pack.rank_order`: 1 when levels get harder exactly in the order asked.
- `pack.unsolvable`, `pack.ungraded`, `pack.duplicates`, `pack.outside_limits` are always required to be 0.

## Rules

- Difficulty is measured on simulated players, not on people. Say that when you report it.
- Do not edit `levels.json` to make a check pass; change the generator, the curve or the limits, and say which.
- Keep the model's rules identical to the game's. If you simplify one, tell the user which and why.
