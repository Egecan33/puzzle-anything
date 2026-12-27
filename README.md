<div align="center">

# Puzzle-Anything

### Describe any puzzle. Get levels that are solvable, graded and in order.

[![CI](https://github.com/Egecan33/puzzle-anything/actions/workflows/ci.yml/badge.svg)](https://github.com/Egecan33/puzzle-anything/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)
[![License: MIT](https://img.shields.io/badge/license-MIT-black)](LICENSE)

[**Live reports: press play on any level**](https://egecan33.github.io/puzzle-anything/)

<img src="assets/report.png" alt="A level report: thirty crate-pushing levels sitting on a sawtooth difficulty curve, each with its board and solution player" width="820">

[Quick start](#quick-start) · [Use it from your coding agent](#use-it-from-your-coding-agent) · [Examples](#three-puzzles-measured) · [How it works](#how-it-works) · [Level checks in CI](#level-checks-in-ci)

</div>

## What it is

You write the rules of a puzzle as a short Python class and a level generator
that is as naive as you like: scatter the pieces at random. Puzzle-Anything
does the rest.

- **Proves every level solvable.** It explores each level's whole state space, so "solvable" is a fact and the shortest solution is the shortest.
- **Measures difficulty.** Simulated players of known skill attempt each level; difficulty is the share of moves a player has to get right to clear it half the time.
- **Fits a curve.** Ask for thirty levels that climb from 20 to 85 with a breather every sixth level, and get the thirty that sit closest to that line.
- **Tests the pack.** `pz check` solves every level again from its data and exits 1 when one is unsolvable, duplicated or off the curve, so a broken level fails the build.

In the crate-pushing example below, 89% of randomly generated rooms cannot be
solved at all. The tool finds that out, throws them away, and hands back a
pack with a measured curve.

## Quick start

```bash
pip install git+https://github.com/Egecan33/puzzle-anything
```

```bash
pz init my-puzzle
```

```bash
pz verify my-puzzle
```

```bash
pz generate my-puzzle
```

`init` writes a small ice-sliding puzzle to start from. `verify` proves the
model follows the interface. `generate` prints what the random generator
produced, writes `levels.json`, and opens the pack up for inspection in
`my-puzzle/.puzzle/report.html`:

```text
Frost Slide: 3,000 random levels: 69% unsolvable, 0 too big to solve, 0 duplicates, 198 outside limits, 719 usable
Wrote 15 levels to my-puzzle/levels.json
```

`pz show my-puzzle 12 --play` prints one level and walks through its solution.
Python 3.10 or newer, standard library only.

## Use it from your coding agent

```bash
pz skill --install .
```

This writes `.claude/skills/puzzle-anything/` (the skill and its level-design
reference) and adds a short block to `AGENTS.md`, so Claude Code, Codex and other agents that read those files
know the workflow. Then ask in plain words:

> Our tube-sorting game needs 40 levels. Start easy, get hard by level 30, and make sure none of them is impossible.

> Players quit at level 14. Is it harder than the levels around it?

The agent reads your rules, writes `puzzle.py`, runs `pz verify`, agrees the
curve with you, generates the pack and reports the measured numbers. The
skill is [`SKILL.md`](src/puzzle_anything/skill/SKILL.md) plus
[`level-design.md`](src/puzzle_anything/skill/level-design.md): the numbers behind
curves, teaching levels, lives and timers, with their sources.

## Three puzzles, measured

Every table below is written by [`scripts/readme_numbers.py`](scripts/readme_numbers.py)
from a fresh run, and CI fails if the README and the run disagree. "Random,
as generated" is what you would ship if you took the generator's first levels
in the order they came out.

### Crate pushing: most random rooms are impossible

[`examples/crate-cellar`](examples/crate-cellar) uses Sokoban rules. A crate
pushed into a corner is stuck for good, so a random room is usually dead on
arrival. · [Live report](https://egecan33.github.io/puzzle-anything/reports/crate-cellar.html)

<!-- numbers:crate-cellar -->
| 30 levels | Random, as generated | After `pz generate` |
| --- | --- | --- |
| Unsolvable levels | 28 | 0 |
| Mean distance from the curve | 15.75 | 0.09 |
| Worst distance from the curve | 28.6 | 0.7 |
| Rank order (1 = always in order) | – | 1 |
| Difficulty, first to last level | 50.8 to 68.7 | 19.3 to 85 |

6,000 random levels tried, seed 7: 5,333 unsolvable (89%), 0 duplicates, 38 outside limits, 629 usable.
<!-- /numbers:crate-cellar -->

### Harder than random: change the good levels

Random rooms rarely come out very hard, so the top of a steep curve has few
levels to choose from. Give the puzzle a `mutate` method that makes one
small change (here, two cells of the room swap places) and set `pack.evolve`.
After the random levels, the tool keeps changing the ones closest to the
worst-served targets and solves every result like any other level.
[`examples/crate-cellar-hard`](examples/crate-cellar-hard) uses the crate rules above. · [Live report](https://egecan33.github.io/puzzle-anything/reports/crate-cellar-hard.html)

<!-- numbers:crate-cellar-hard -->
| 20 levels, 6,000 tries | All random | 3,000 random, then 3,000 mutated |
| --- | --- | --- |
| Mean distance from the curve | 1.07 | 0.24 |
| Worst distance from the curve | 5.7 | 2.2 |
| Hardest level in the pack | 91.4 | 93.8 |
| Usable levels in the last 3,000 tries | 9% | 43% |

Target curve 60 to 96, seed 7.
<!-- /numbers:crate-cellar-hard -->

### Tube sorting: from "tap anything" to hard

[`examples/paint-pour`](examples/paint-pour) is the pour-and-sort puzzle of
mobile charts. Most small racks clear with random taps; the hard ones are
rare and look the same at a glance. · [Live report](https://egecan33.github.io/puzzle-anything/reports/paint-pour.html)

<!-- numbers:paint-pour -->
| 24 levels | Random, as generated | After `pz generate` |
| --- | --- | --- |
| Unsolvable levels | 4 | 0 |
| Mean distance from the curve | 32.84 | 0.14 |
| Worst distance from the curve | 71.7 | 0.4 |
| Rank order (1 = always in order) | 0.11 | 1 |
| Difficulty, first to last level | 0 to 0 | 0 to 74.8 |

4,000 random levels tried, seed 7: 785 unsolvable (20%), 58 duplicates, 27 outside limits, 3,130 usable.
<!-- /numbers:paint-pour -->

### The 8-puzzle: checked against known mathematics

[`examples/sliding-tiles`](examples/sliding-tiles) is the classic sliding
puzzle. Exactly half of all shuffles are unsolvable and no position needs
more than 31 moves; the test suite confirms the solver reproduces both
facts. · [Live report](https://egecan33.github.io/puzzle-anything/reports/sliding-tiles.html)

<!-- numbers:sliding-tiles -->
| 12 levels | Random, as generated | After `pz generate` |
| --- | --- | --- |
| Unsolvable levels | 2 | 0 |
| Mean distance from the curve | 4.54 | 0.84 |
| Worst distance from the curve | 9.3 | 3 |
| Rank order (1 = always in order) | -0.59 | 1 |
| Difficulty, first to last level | 81.8 to 77.2 | 73 to 83.1 |

160 random levels tried, seed 7: 76 unsolvable (48%), 0 duplicates, 0 outside limits, 84 usable.
<!-- /numbers:sliding-tiles -->

## How it works

```mermaid
flowchart LR
    R[Your rules] --> M[puzzle.py<br>rules + naive generator]
    M --> V[pz verify<br>is the model sound?]
    V --> G[pz generate<br>thousands of random levels]
    G --> S[solve each one in full]
    S --> D[measure difficulty]
    D --> C[fit to the curve]
    C --> L[levels.json + report]
    L --> K[pz check in CI]
```

**Solving.** Each level is explored breadth first until every reachable
position is known. That gives the exact shortest solution, the positions from
which the level can no longer be won, and a map of which move is right
everywhere.

**Difficulty.** A simulated player picks a right move with probability *s*
and a random one otherwise, and fails on entering a dead end or after wasting
more than a few moves (`patience`, 6 by default). Difficulty is the *s* at
which that player clears the level half the time, on a 0 to 100 scale: 0
means random tapping works, 85 means 85% of moves have to be right. Longer
solutions and more dead ends both push it up. The report also shows clear
rates for three fixed players (60%, 80% and 95% of moves right).

**The curve.** `ramp` climbs in a straight line; `sawtooth` drops by `drop`
every `period` levels to give players a breather. Each slot gets the unused
level closest to its target, scarce extremes first. With `pack.evolve` set,
levels changed from the same random level count as one family, and a pack
takes at most one level from each.

**Checks.** `pack.unsolvable`, `pack.ungraded`, `pack.duplicates` and
`pack.outside_limits` must always be 0. Add your own bands on the curve fit
or on single levels:

```json
"bands": {
  "pack.curve_error.mean": [null, 3],
  "level.1.clear.new": [0.6, null]
}
```

Design notes are in [`docs/DESIGN.md`](docs/DESIGN.md); what has been tested
and how is in [`docs/VALIDATION.md`](docs/VALIDATION.md).

## Level checks in CI

```yaml
- run: pip install git+https://github.com/Egecan33/puzzle-anything
- run: pz verify levels/
- run: pz check levels/
```

`pz check` trusts nothing stored in `levels.json`: it solves every level
again, so a hand edit or a rule change that breaks level 23 turns the build
red.

## Commands

| Command | What it does |
| --- | --- |
| `pz init <dir>` | Create a starter project |
| `pz verify [dir]` | Check the model: seeded generator, untouched positions, honest `lost`, levels small enough to solve |
| `pz generate [dir]` | Generate random levels, keep the usable ones, fit them to the curve, write `levels.json` and a report |
| `pz check [dir]` | Solve every level in `levels.json` again and test the pack; exit 1 on failure |
| `pz show [dir] <n>` | Print level *n* and its shortest solution (`--play` for every board) |
| `pz skill` | Print the agent skill, or install it with `--install <dir>` |

## The model interface

```python
from puzzle_anything import Puzzle

class MyPuzzle(Puzzle):
    defaults = {"size": 7, "rocks": 6}            # numbers that shape a level
    legend = {"#": "wall", "@": "player", "E": "goal"}

    def generate(self, rng): ...                  # one random level, as JSON-friendly data
    def start(self, level): ...                   # the opening position (hashable)
    def moves(self, state): ...                   # legal moves here
    def apply(self, state, move): ...             # the position after a move (a new state)
    def solved(self, state): ...                  # is this a win?

    # optional
    def mutate(self, level, rng): ...             # the level with one small change, for pack.evolve
    def lost(self, state): ...                    # obviously unwinnable: a speed-up only
    def render(self, state): ...                  # rows of characters for the report
    def describe(self, move): ...                 # a move in words
```

The shipped puzzles are between 55 and 120 lines each and make good starting
points: [crate pushing](examples/crate-cellar/puzzle.py),
[tube sorting](examples/paint-pour/puzzle.py),
[sliding tiles](examples/sliding-tiles/puzzle.py).

## Sibling projects

[Balance-Anything](https://github.com/Egecan33/balance-anything) does the
same job for versus games and their numbers: bots play your rules thousands
of times and band tests fail the build when balance drifts.
[Migrate-Anything](https://github.com/Egecan33/migrate-anything) does it for
ports and rewrites: it records what the old code does and fails the build when
the new code differs.

## Roadmap

- A heuristic solver for levels larger than memory
- Difficulty models fitted to recorded player attempts
- Exporters for Unity ScriptableObjects and Godot resources
- A playable level page, so a pack can be tried in the browser

## Contributing

New example puzzles are the most useful contribution: a `puzzle.py`, a
`puzzle.json` and a generated pack. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT
