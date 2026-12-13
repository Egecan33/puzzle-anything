## Puzzle levels (puzzle-anything)

Levels for this project's puzzles are generated and checked with `pz` (https://github.com/Egecan33/puzzle-anything).

- Rules model: `puzzle.py`; settings and curve: `puzzle.json`; the pack: `levels.json`.
- After changing rules or levels run `pz verify <dir>` then `pz check <dir>`; exit code 1 means a level is unsolvable, duplicated or off the curve.
- `pz generate <dir>` rebuilds the pack. Do not hand-edit `levels.json` to make a check pass.
- Quote the tool's output when you state that a level is solvable or how hard it is.
