# Validation

What has been run, and what each run shows. Updated with each release.

## Unreleased

| Check | How | Result |
| --- | --- | --- |
| Evolving reaches further than random | A corridor puzzle whose generator stops well short of the curve's end, before and after 120 mutated levels | worst distance from the curve above 15 before, below 5 after |
| Evolving at an equal number of tries | `crate-cellar-hard`: 6,000 random rooms against 3,000 random and 3,000 mutated, in `scripts/readme_numbers.py` | the README table; regenerated in CI |
| Determinism | The same mutated levels on 1 and 3 worker processes | identical |
| One level per family | Families of the levels in an evolved pack | all different |
| `mutate` checks | `pz verify` against a `mutate` that edits its input, uses unseeded randomness, returns data that is not JSON-safe, or drops a needed field | each rejected by the `mutate` check |
| Missing `mutate` | `pack.evolve` set on a puzzle without the method | `pz verify` fails and evolving stops with a message |
| Skill install | `pz skill --install` into an empty folder | every file `SKILL.md` links to is there and matches the shipped one |

## 0.1.0

| Check | How | Result |
| --- | --- | --- |
| Unit and end-to-end tests | `pytest -q` on Python 3.11 (macOS); CI runs 3.10, 3.12 and 3.13 on Linux | 29 tests pass |
| Known answer: reachable positions | The 8-puzzle walked outward from the solved position with the shipped rules | 181,440 positions, half of 9! |
| Known answer: hardest positions | Same walk | deepest positions are 31 moves away and there are exactly two; the solver returns 31 for one of them |
| Known answer: solvability | Solver verdict on random shuffles against the inversion-parity rule | agree on every shuffle tested |
| Solver against an independent search | Shortest-solution length of shipped crate and tube levels, recomputed by a separate breadth-first search in the test file | equal |
| Stored solutions | Every stored solution replayed move by move with the rules | each move legal, each ends solved, length equals the reported shortest |
| Determinism | The same candidates on 1 and 3 worker processes; grading the same level twice | identical |
| Skill and clear rate | Clear rate at skills 0 to 1 on a corridor with a pit | never falls as skill rises; 1.0 at perfect play |
| Difficulty direction | Corridors of length 1, 4, 10, 30, with and without a pit | 0 for one move; rises with length; higher with the pit |
| Model checks | `pz verify` against a model with unseeded randomness, one that returns no position, one whose levels are not JSON-safe, and one whose `lost` is wrong | each rejected by the matching check |
| Pack checks | `pz check` on a pack with a duplicated level and a walled-in exit | exit 1, both named |
| Shipped packs | `pz verify` and `pz check` on all three | every check passes |
| README tables | `python scripts/readme_numbers.py --check`, which also regenerates each shipped pack | README and `levels.json` match a fresh run |

## Scope notes

- Difficulty is measured on simulated players. It has not been compared with clear rates of human players.
- The simulated player knows the right move with a fixed probability everywhere; it does not model a person finding some moves harder to see than others.
- Levels are solved exhaustively, so a level's reachable positions have to fit under `grading.max_states`. The 8-puzzle example raises it to 200,000.
- Rules must be deterministic with full information: no dice after the level starts, no hidden pieces.
- The curve can only use levels the generator produces. When a target is harder than anything generated, the nearest level is used and `pack.curve_error.max` shows the gap.
- The equal-tries comparison is one puzzle, one curve and one seed. How much mutation helps depends on the puzzle and on what `mutate` changes.
- One level per family stops near-copies of one random level from sharing a pack. It does not measure how alike two levels from different families look.
- `mutate` keeps the parent's parameters, so evolving cannot reach board sizes or piece counts outside `vary`.
- Two levels count as duplicates when their level data is identical; mirrored or rotated copies are counted as different levels.
