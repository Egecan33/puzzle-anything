# Changelog

## 0.1.0 - 2026-12-13

First release.

- `Puzzle` interface for single-player puzzle rules with a naive level generator.
- Exhaustive solver: exact shortest solution, unwinnable positions, state-space size.
- Difficulty as the skill a simulated player needs to clear a level half the time; clear rates for three fixed players.
- `pz init`, `pz verify`, `pz generate`, `pz check`, `pz show`, `pz skill`.
- Difficulty curves (`ramp`, `sawtooth`), per-level limits and pack bands.
- Static HTML report with a solution player for every level.
- Coding-agent skill and `AGENTS.md` block.
- Three example puzzles: crate pushing, tube sorting and the 8-puzzle.
