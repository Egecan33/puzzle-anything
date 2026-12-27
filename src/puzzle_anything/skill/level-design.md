# Level design

Numbers, formulas and sources behind the "Level design" rules in [SKILL.md](SKILL.md). Labels: [measured] data a source reports; [practice] a studio's or teardown's description; [derived] computed from cited numbers or a standard formula; [convention] a reasonable default with no source. Tool defaults (patience 6, skills 0.60/0.80/0.95, 60,000 states) are settings, not findings.

## 1. Lives, move limits and timers

A simulated player gets `length + patience` moves, so `patience` is the number of wasted moves the game forgives.

| Game rule | `grading.patience` |
|---|---|
| H hearts, one lost per mistake | H − 1: 3 hearts give 2 [derived] |
| Move limit | the spare moves; ship each limit as `length + patience` (18 + 6 = 24) [derived] |

A shipped arrow game allows 3 mistakes ([Arrow Explorer listing, accessed 2026](https://apps.apple.com/us/app/-/id6758128529)) [practice]; check whether the third or the fourth ends the attempt.

Keep hearts, counters and clocks out of the state: positions with no hearts left become dead ends, so `traps` and `states` grow, and the budget already counts mistakes.

**Timers.** Use `T = r + t × (length + patience)` [convention]; no source gives a timer rule for mobile puzzles. Take `t`, the seconds per move of slower testers, and `r`, the time to read the board, from a pilot, and refit after 20–30 playtests [convention]. Board size is no guide: median solve times ran from 15 s to 11 min across 45 Rush Hour puzzles of one size ([Jarušek & Pelánek, 2011](https://cdn.aaai.org/ocs/2518/2518-11200-1-PB.pdf)) [measured].

With player data, fit each level. Log solve time linear in skill ([Pelánek & Jarušek, 2015](https://is.muni.cz/publication/1338740/en/Student-Modeling-Based-on-Problem-Solving-Times/Pelanek-Jarusek)) implies log-normal times, unchecked on raw puzzle data. For a level's log-time mean μ and spread σ, the limit that lets a share p finish is `exp(μ + z·σ)`, with z = 0.84 for p = 0.8 and 1.28 for 0.9 [derived]. Treat timeouts, fails and quits as right-censored times (Kaplan–Meier); dropping them biases limits down [derived].

Log timeouts apart from other fails; if they are over half the fails on a normal level, the timer sets its difficulty [convention].

## 2. Puzzles where pieces only leave the board

In arrow, escape and tap-away puzzles a tap removes a piece whose exit path is clear and otherwise changes nothing. Draw i → j when piece j sits on i's path. The level is solvable exactly when this blocking graph has no cycle, and any free piece may go first (a standard argument, not a published proof). A curled piece blocking itself is a cycle of one.

There are no dead ends and every removal is on a shortest solution, so random tapping clears the level and `difficulty` reads 0. What is hard is spotting a free piece. With the stuck tap as a move that returns the same position, a random tapper wastes (m − f)/f taps per removal when f of the m remaining pieces are free [derived].

Also report depth (topological layers), free share f/m, a non-repeating guesser's expected wrong taps, the sum of (m − f)/(f + 1) over removals [derived], and distance to the first blocker. None is tested against people for arrow games.

The state is the set of pieces left, so a level has up to 2^n states: 16 pieces that block nothing already pass the default 60,000 [derived]. Keep boards smaller or raise `grading.max_states`; on boards too big to search, the cycle check still certifies solvability.

## 3. What predicts human difficulty

Correlation with median solving time, Pearson / Spearman ([Jarušek & Pelánek, 2011](https://cdn.aaai.org/ocs/2518/2518-11200-1-PB.pdf)) [measured]:

| Puzzle | Moves undoable | Shortest solution | Imperfect-player model |
|---|---|---|---|
| Rush Hour | yes | 0.77 / 0.90 | 0.75 / 0.90 |
| Sokoban | no | 0.19 / 0.41 | 0.39 / 0.61 |

State-space size did not correlate significantly (Sokoban −0.11 / −0.07), while counterintuitive moves on the shortest path reached 0.52 / 0.69 ([Jarušek & Pelánek, 2010](https://www.fi.muni.cz/~xpelanek/publications/stairs2010-final.pdf)) [measured].

So `length` is a fair baseline only when moves can be undone. Otherwise (tubes, crates, buses) rank by `difficulty`, an imperfect-player model of the same random-or-optimal kind, beside `traps`. Never score difficulty by `states`. Irreversibility as the cause is the authors' hypothesis.

## 4. Teaching a new element

`vary` and the curve cover a whole pack, with no per-level gating, so each section that adds an element is its own pack.

- One at a time: Portal, Portal 2, Braid and Lemmings introduce each skill alone in simple puzzles, then combine it with earlier ones ([Linehan et al., 2014](https://doi.org/10.1145/2658537.2658695), abstract only).
- The element must matter. Fogleman keeps only Rush Hour puzzles in which every piece changes the solution ([Fogleman, 2018](https://www.michaelfogleman.com/rush/)). A Refraction level meant to practise adding fractions was solvable with a distractor piece ([Smith, Butler & Popović, 2013](https://grail.cs.washington.edu/wp-content/uploads/2015/08/smith2013qop.pdf)). The ablation in SKILL.md is the cheap check.
- Teaching levels should be nearly unfailable: `clear.new` ≥ 0.95 [convention].
- Royal Match gives each new mechanic 2–3 learning boards before a spike and adds 11 new blocks over levels 1–91 ([Gamigion, 2025](https://www.gamigion.com/royal-match-level-design-insights/), one third-party teardown) [practice], about one per 8 levels [derived].
- Learning shifted difficulty curves across more than 175 million sessions of one game ([Isaksen & Nealen, 2015](https://cdn.aaai.org/ojs/12846/12846-52-16362-1-2-20201228.pdf)) [measured]. Simulated players do not learn, so an introducing level is harder for people than its `difficulty` says.
- Tutorials raised play time by up to 29% only in the most complex of 3 games, with no significant effect in the simpler two ([Andersen et al., 2012](https://grail.cs.washington.edu/wp-content/uploads/2015/08/andersen2012tio.pdf)) [measured].

## 5. Curve shape

Casual puzzles climb to a hard level, then drop to an easier one. In Royal Match levels 1–100 ([Gamigion, 2025](https://www.gamigion.com/royal-match-level-design-insights/)) [practice], hard levels fall at 39, 45, 49, 55, 65, 75, 85 and 95, super-hard at 59, 69, 79, 89 and 99, and an instant-win bonus level every 10th level from 20: 13% spikes, 9% breathers [derived]. Move budgets shrink from 30–38 to 23–27, about 25–30% [derived]. `sawtooth` lowers one level by `drop` every `period` levels; `period` 10 gives this rhythm [derived].

- Peak-end: reordering the same levels changed how hard players remembered a game; effects on fun were mixed ([Gutwin et al., 2016](https://doi.org/10.1145/2858036.2858419)). End each section on an easy level [convention].
- With 10,000 and 70,000 players, people played longer when a maths game was easier ([Lomas et al., 2013](https://doi.org/10.1145/2470654.2470668)) [measured]; moderate difficulty won only when players chose it (n = 10,472; [Lomas et al., 2017](https://doi.org/10.1145/3025453.3025638)) [measured].
- Playrix avoids runs of levels at 92–95% fail rates ([Game World Observer, 2019](https://gameworldobserver.com/2019/09/27/playrix-levels-elements-match-3)) [practice].

## 6. Capacity and slack per puzzle family

Capacities that guarantee a solution:
- Tubes: Ito et al. proved that k ≥ ⌈(h − 1)n/h⌉ empty tubes suffice for n filled tubes of height h, so 6 for h = 4, n = 8 ([Ito et al., 2022](https://arxiv.org/abs/2202.09495)) [derived]. In general, solvability is NP-complete even with 2 colours.
- Bus or parking queues: spots ≥ colours is trivial without traffic blocking; with blocking, one spot and two colours are NP-complete ([Ishibashi et al., 2025](https://arxiv.org/html/2505.09165)).
- Triple-match trays: 2C + 1 slots for C colours never overflow, as a tray without a finished triple holds at most 2 tiles per colour [derived].

Above a threshold every order wins. Below it, find k*, the smallest capacity that still solves (run `pz` at k = 0, 1, 2…), and report slack s = k − k*: s ≥ 2 on teaching levels, s = 0 on hard ones [convention].

| Family | Solver | Difficulty features | Quick check |
|---|---|---|---|
| Escape, arrow | topological sort | stuck tap, depth, free share | cycle: unsolvable |
| Tube or ball sort | search; tubes as a sorted multiset | `difficulty`, `traps`, slack | Ito bound: easy |
| Parking, bus | search: release order, slots, queue | k*, colours in view | spots ≥ colours: trivial |
| Tray matching | search: removed tiles, tray | k*, colours, choices | 2C + 1 slots: safe |
| Sliding blocks | breadth-first search | `length` (section 3), walls | every piece matters |
| Crate pushing | search; dead squares in `lost()` | `difficulty`, `traps`, counterintuitive moves | `states` under the limit |

## 7. Checking a pack against people

- First attempts only: retries come from players who failed and saw the level. With per-player chances p_i, first attempts estimate the mean of p_i; clears ÷ attempts tends to their lower harmonic mean [derived].
- Wilson 95% intervals: 7/10: 0.40–0.89; 3/10: 0.11–0.60; 0/10: 0–0.28 [derived].
- A level's difficulty is within about 1 logit after 8 passes and 8 fails; the standard error is 2/√N to 3/√N logits ([Linacre, 1994](https://www.rasch.org/rmt/rmt74m.htm)) [derived], so 16–35 players per level.
- Pool when testers are few: 8 testers on 100 levels give 800 first attempts, enough for 3–5 shared parameters [convention]. Fit `logit p_human = a + b·logit p_sim + c·[new element]`, with p_sim a level's `clear.new` (or the clear rate that tracks testers best) clipped to 0.01–0.99, the shape of King's binomial regression with level-type terms ([Gudmundsson et al., 2018](https://www.gwern.net/doc/reinforcement-learning/imitation-learning/2018-gudmundsson.pdf)), or pool neighbouring levels into blocks.
- Report Spearman first: dropping one Sokoban puzzle moved Pearson from 0.39 to 0.80 while Spearman held ([Jarušek & Pelánek, 2011](https://cdn.aaai.org/ocs/2518/2518-11200-1-PB.pdf)) [measured]. ρ ≥ 0.7 on 20 or more levels is a reasonable bar [convention].
- Hold levels out. King fitted 800 levels and tested 200 newer ones, with errors of 4.0–6.6 points; Rovio cross-validated over levels, with a pass-rate mean absolute error near 0.11 (11 points) ([Gudmundsson et al., 2018](https://www.gwern.net/doc/reinforcement-learning/imitation-learning/2018-gudmundsson.pdf); [Roohi et al., 2020](https://arxiv.org/abs/2008.12937)) [measured]. About 5% of held-out levels should miss their 95% band [derived]; a small fit claiming much better is probably overfit [convention].

## 8. Generating levels

- Backward search from the solved state yields only solvable levels; Taylor & Parberry keep the farthest state ([2011](https://ianparberry.com/techreports/LARC-2011-01.pdf)). For escape puzzles, insert pieces in reverse removal order, each with a clear path [derived].
- Generate and test: keep `generate` naive and let the solver decide, as Tatham's generators do ([Tatham, accessed 2026](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/devel/writing.html)).
- Hard levels are rare: across 476,118 6×6 Rush Hour puzzles the commonest optimal length is 11 and the longest 51 ([Fogleman, 2018](https://www.michaelfogleman.com/rush/)) [measured]. Write `mutate` and set `pack.evolve`, raise `pack.candidates`, or add parameters.
- Plot an expressive range (`length` against `difficulty`) and grow the sample until it stops changing; it shows bias, not variety ([Shaker, Smith & Yannakakis, 2016](http://pcgbook.com/chapter12.pdf)).
- Models propose, solvers decide: a fine-tuned GPT-2 met a requested Sokoban solution length 17% of the time ([Todd et al., 2023](https://arxiv.org/abs/2302.05817)) [measured]. Run every model-made level through `pz check`.
