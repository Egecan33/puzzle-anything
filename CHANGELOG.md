# Changelog

## 0.2.0 - 2026-12-28

- The agent skill has a level design section: patience as lives, stuck taps, one element per section, teaching levels, timers, with sources in `skill/level-design.md`.
- `pz skill --install` copies every file of the skill.
- `pack.evolve` and `pz generate --evolve N`: after the random levels, change usable ones towards the parts of the curve they miss. Needs the new optional `mutate(level, rng)` method; packs without it are unchanged.
- A pack takes at most one level from each family of mutated levels.
- `pz verify` checks `mutate`: same seed, same change; the original left untouched; JSON-safe; the result can be started.
- New example pack `crate-cellar-hard`.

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
