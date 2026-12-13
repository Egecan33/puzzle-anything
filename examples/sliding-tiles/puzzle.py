"""Sliding Tiles: the classic 8-puzzle.

Eight numbered tiles and one gap in a 3 by 3 frame; slide tiles into the gap
until they read 1 to 8 in order. The mathematics is settled, which makes it a
good test of the tool: exactly half of all shuffles can never be solved, and
no position needs more than 31 moves.
"""

from puzzle_anything import Puzzle

SLIDE = {"up": -3, "down": 3, "left": -1, "right": 1}  # the direction the gap moves


class SlidingTiles(Puzzle):
    name = "Sliding Tiles"
    defaults = {}
    legend = {" ": "floor"}
    GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)

    def generate(self, rng):
        tiles = list(self.GOAL)
        rng.shuffle(tiles)  # the obvious way to shuffle, and wrong half the time
        return {"tiles": tiles}

    def start(self, level):
        return tuple(level["tiles"])

    def moves(self, state):
        gap = state.index(0)
        out = []
        if gap >= 3:
            out.append("up")
        if gap < 6:
            out.append("down")
        if gap % 3:
            out.append("left")
        if gap % 3 != 2:
            out.append("right")
        return out

    def apply(self, state, move):
        gap = state.index(0)
        other = gap + SLIDE[move]
        tiles = list(state)
        tiles[gap], tiles[other] = tiles[other], tiles[gap]
        return tuple(tiles)

    def solved(self, state):
        return state == self.GOAL

    def render(self, state):
        return ["".join(str(t) if t else " " for t in state[r:r + 3]) for r in (0, 3, 6)]

    def describe(self, move):
        return f"gap {move}"
