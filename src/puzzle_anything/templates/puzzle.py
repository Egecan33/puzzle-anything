"""Frost Slide: a starter puzzle. Replace it with your own rules.

You stand on ice. Pick a direction and you slide until a rock or the wall
stops you. Come to rest on the exit to win. Slide into a pocket with no way
out and the level is lost, though nothing tells you so.
"""

from puzzle_anything import Puzzle

STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class FrostSlide(Puzzle):
    name = "Frost Slide"
    # Every number that shapes a level. `vary` in puzzle.json can pick these per level.
    defaults = {"size": 7, "rocks": 6}
    # How the report draws each character of `render`.
    legend = {"#": "wall", " ": "floor", "@": "player", "E": "goal"}

    def generate(self, rng):
        """A naive generator is enough: unsolvable and trivial levels are thrown away for you."""
        n = self.params["size"]
        cells = [(x, y) for y in range(n) for x in range(n)]
        rng.shuffle(cells)
        rocks, start, exit_ = set(cells[:self.params["rocks"]]), cells[-1], cells[-2]
        rows = []
        for y in range(n):
            rows.append("".join("#" if (x, y) in rocks else "@" if (x, y) == start else "E" if (x, y) == exit_ else " "
                                for x in range(n)))
        return {"rows": rows}

    def start(self, level):
        rows = level["rows"]
        self.n = len(rows)
        self.rocks = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "#"}
        self.exit = next((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "E")
        return next((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "@")

    def _slide(self, pos, move):
        (x, y), (dx, dy) = pos, STEP[move]
        while 0 <= x + dx < self.n and 0 <= y + dy < self.n and (x + dx, y + dy) not in self.rocks:
            x, y = x + dx, y + dy
        return (x, y)

    def moves(self, state):
        return [m for m in STEP if self._slide(state, m) != state]

    def apply(self, state, move):
        return self._slide(state, move)

    def solved(self, state):
        return state == self.exit

    def render(self, state):
        return ["".join("#" if (x, y) in self.rocks else "@" if (x, y) == state else "E" if (x, y) == self.exit else " "
                        for x in range(self.n)) for y in range(self.n)]
