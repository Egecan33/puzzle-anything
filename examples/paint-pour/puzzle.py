"""Paint Pour: a tube-sorting puzzle of the kind mobile players know well.

Each tube holds layers of paint. Pour the top colour of one tube into another
that is empty or topped with the same colour, until every tube holds a single
colour. With too few spare tubes a shuffled rack cannot be sorted at all, and
nothing about the rack tells you so at a glance.
"""

from puzzle_anything import Puzzle


class PaintPour(Puzzle):
    name = "Paint Pour"
    defaults = {"colours": 3, "height": 3, "spare": 2}
    legend = {str(i): i for i in range(1, 9)} | {"·": "floor"}

    def generate(self, rng):
        c, h = self.params["colours"], self.params["height"]
        paint = [colour for colour in range(1, c + 1) for _ in range(h)]
        rng.shuffle(paint)
        tubes = [paint[i * h:(i + 1) * h] for i in range(c)] + [[] for _ in range(self.params["spare"])]
        return {"tubes": tubes}  # each tube bottom to top

    def start(self, level):
        self.height = max(self.params["height"], max(len(t) for t in level["tubes"]))
        return tuple(sorted(tuple(t) for t in level["tubes"]))

    def _pour(self, state, a, b):
        src, dst = state[a], state[b]
        if not src or len(dst) == self.height or (dst and dst[-1] != src[-1]):
            return None
        run = 1
        while run < len(src) and src[-run - 1] == src[-1]:
            run += 1
        if not dst and run == len(src):
            return None  # moving a whole tube into an empty one changes nothing
        n = min(run, self.height - len(dst))
        tubes = list(state)
        tubes[a], tubes[b] = src[:-n], dst + src[-n:]
        return tuple(sorted(tubes))

    def moves(self, state):
        out, seen = [], set()
        for a in range(len(state)):
            for b in range(len(state)):
                if a != b:
                    nxt = self._pour(state, a, b)
                    if nxt is not None and nxt not in seen:  # two identical tubes give the same pour
                        seen.add(nxt)
                        out.append((a, b))
        return out

    def apply(self, state, move):
        return self._pour(state, *move)

    def solved(self, state):
        return all(not t or (len(t) == self.height and len(set(t)) == 1) for t in state)

    def render(self, state):
        return ["".join(str(t[y]) if y < len(t) else "·" for t in state) for y in range(self.height - 1, -1, -1)]

    def describe(self, move):
        return f"pour tube {move[0] + 1} into tube {move[1] + 1}"
