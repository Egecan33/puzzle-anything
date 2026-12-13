# Contributing

## Setup

```bash
pip install -e . pytest
```

```bash
pytest -q
```

## Adding an example puzzle

1. Create `examples/<name>/puzzle.py` and `puzzle.json` (`pz init` gives a starting point).
2. `pz verify examples/<name>` must show no `fail`.
3. `pz generate examples/<name> --report docs/reports/<name>.html` and commit the `levels.json` it writes.
4. Add the name to `EXAMPLES` in `scripts/readme_numbers.py`, add a section with `<!-- numbers:<name> -->` markers to the README, and run `python scripts/readme_numbers.py`.

Use rules that are your own or in the public domain.

## Rules for changes

- Numbers in the README come from `scripts/readme_numbers.py`, never from typing.
- A claim in the README or docs needs a run behind it; add the run to `docs/VALIDATION.md`.
- Keep the package free of dependencies.
