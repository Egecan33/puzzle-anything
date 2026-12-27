# Design notes

## The idea

Level design for a puzzle game has three questions that are tedious to answer
by hand: can this level be solved, how hard is it, and does the pack get
harder at the pace we want. All three can be computed once the rules exist as
code. Puzzle-Anything asks for the rules and a naive level generator, and
computes the answers.

## Choices

**A naive generator on purpose.** Writing a generator that only emits good
levels is hard and specific to each puzzle. Writing one that scatters pieces
is five lines. Filtering thousands of random levels through an exact solver
is cheap, so the tool asks for the easy generator and does the filtering.

**Mutation for the levels random misses.** `pack.evolve` spends extra tries on
changed copies of usable levels. Before each round of 100 the pack is fitted
as if it were final; a slot is then drawn with a chance proportional to its
distance from the target, and its parent comes from the eight nearest
families. Children join the pool, so hard levels are reached in steps. The
author writes only `mutate`, one small random change, and may be as naive
there as in `generate`. The round size is fixed so that the number of worker
processes cannot change the result. A family is everything descended from one
random level; one level per family goes into a pack, because a level and its
child differ by a single change.

**Exhaustive search.** A level is explored breadth first until every
reachable position is known. This gives exact answers (shortest solution,
unwinnable positions, the right move everywhere) and needs no heuristic from
the author. The price is a limit on level size, `grading.max_states`, 60,000
positions by default. `pz verify` reports how the sample levels sit against
it.

**Difficulty as required skill.** A simulated player picks a move on a
shortest solution with probability *s* and a random legal move otherwise. The
attempt fails on entering an unwinnable position or after wasting more than
`patience` moves. Difficulty is the smallest *s* at which the player clears
the level in at least half of `trials` attempts, found by bisection and
reported on a 0 to 100 scale. Every trial draws the same random numbers at
every skill, so the clear rate rises with skill and the bisection is stable.
The number has a plain reading ("85% of moves have to be right") and it rises
with solution length and with dead ends, the two things that make a level
hard under these rules.

**One number per level, three players for context.** The curve is fitted on
difficulty alone. Clear rates of players at 60%, 80% and 95% are reported per
level and can carry bands of their own, such as "new players clear level 1 at
least 60% of the time".

**Seeds everywhere.** Candidate *i* is generated from `seed:i`, so the same
config gives the same pack on any machine and any number of worker
processes. CI regenerates the shipped packs and compares them.

**`pz check` trusts nothing.** It reads only the level data and solves each
level again. Stored difficulty and solutions are for the game to use; they
are never taken as evidence.

**Standard library only.** Installing a level tool should not pull in a
scientific stack.

## Files

| File | Role |
| --- | --- |
| `puzzle.py` | The `Puzzle` interface |
| `solve.py` | State-space exploration, shortest solution, clear rates, difficulty |
| `pack.py` | Config, candidates, curve targets, selection, pack metrics, bands |
| `verify.py` | Model checks |
| `report.py` | The HTML report |
| `cli.py` | The `pz` command |
