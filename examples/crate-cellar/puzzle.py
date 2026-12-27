"""Crate Cellar: the classic crate-pushing puzzle (Sokoban rules).

Walk around a walled room and push every crate onto a marked spot. Crates can
only be pushed, one at a time, never pulled, so a crate shoved into a corner
stays there for good. That is what makes the puzzle hard, and what makes a
random room so often impossible.

The generator below is deliberately naive: it scatters walls, spots, crates
and the player at random and hopes for the best.
"""

from puzzle_anything import Puzzle

STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class CrateCellar(Puzzle):
    name = "Crate Cellar"
    defaults = {"width": 6, "height": 6, "crates": 2, "pillars": 4}
    legend = {"#": "wall", " ": "floor", "@": "player", "+": "player", "$": "piece", ".": "goal", "*": "done"}

    def generate(self, rng):
        w, h = self.params["width"], self.params["height"]
        cells = [(x, y) for y in range(1, h - 1) for x in range(1, w - 1)]
        rng.shuffle(cells)
        take = iter(cells)
        pillars = {next(take) for _ in range(self.params["pillars"])}
        spots = {next(take) for _ in range(self.params["crates"])}
        crates = {next(take) for _ in range(self.params["crates"])}
        player = next(take)
        rows = []
        for y in range(h):
            row = ""
            for x in range(w):
                p = (x, y)
                if x in (0, w - 1) or y in (0, h - 1) or p in pillars:
                    row += "#"
                elif p in crates:
                    row += "$"
                elif p in spots:
                    row += "."
                elif p == player:
                    row += "@"
                else:
                    row += " "
            rows.append(row)
        return {"rows": rows}

    def mutate(self, level, rng):
        """Swap two different cells of the room: a pillar, crate, spot or the player changes places."""
        rows = [list(row) for row in level["rows"]]
        inner = [(x, y) for y in range(1, len(rows) - 1) for x in range(1, len(rows[0]) - 1)]
        ax, ay = rng.choice(inner)
        bx, by = rng.choice([(x, y) for x, y in inner if rows[y][x] != rows[ay][ax]])
        rows[ay][ax], rows[by][bx] = rows[by][bx], rows[ay][ax]
        return {"rows": ["".join(row) for row in rows]}

    def start(self, level):
        rows = level["rows"]
        self.walls = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}
        self.spots = frozenset((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in ".*+")
        self.size = (len(rows[0]), len(rows))
        crates = frozenset((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in "$*")
        player = next((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in "@+")
        return (player, crates)

    def moves(self, state):
        (px, py), crates = state
        out = []
        for name, (dx, dy) in STEP.items():
            ahead = (px + dx, py + dy)
            if ahead in self.walls:
                continue
            if ahead in crates:
                beyond = (px + 2 * dx, py + 2 * dy)
                if beyond in self.walls or beyond in crates:
                    continue
            out.append(name)
        return out

    def apply(self, state, move):
        (px, py), crates = state
        dx, dy = STEP[move]
        ahead = (px + dx, py + dy)
        if ahead in crates:
            crates = crates - {ahead} | {(px + 2 * dx, py + 2 * dy)}
        return (ahead, crates)

    def solved(self, state):
        return state[1] == self.spots

    def lost(self, state):
        # A crate wedged in a corner, off its spot, can never move again.
        for x, y in state[1] - self.spots:
            side = (x - 1, y) in self.walls or (x + 1, y) in self.walls
            above = (x, y - 1) in self.walls or (x, y + 1) in self.walls
            if side and above:
                return True
        return False

    def render(self, state):
        player, crates = state
        w, h = self.size
        rows = []
        for y in range(h):
            row = ""
            for x in range(w):
                p = (x, y)
                if p in self.walls:
                    row += "#"
                elif p in crates:
                    row += "*" if p in self.spots else "$"
                elif p == player:
                    row += "+" if p in self.spots else "@"
                else:
                    row += "." if p in self.spots else " "
            rows.append(row)
        return rows
