*This project has been created as part of the 42 curriculum by okahrama, btop.*

# A-Maze-ing

## Description

A-Maze-ing reads a configuration file, generates a random (seed-reproducible)
maze, writes it to a file in the subject's hexadecimal wall format and shows it
in an interactive terminal view. Two modes are supported:

- `PERFECT=True`: a perfect maze, exactly one path between entry and exit.
- `PERFECT=False` (default): a Pac-Man-like board, fully connected, with many
  independent loops and no dead-end at all (bonus), corners and centre open.

Every maze contains a visible "42" made of fully closed cells (when the grid
is at least 9x7) and never contains a 3x3 fully open area.

## Instructions

Requirements: Python 3.10+. No third-party runtime dependency.

```bash
make install        # flake8, mypy, build (dev tools)
make run            # python3 a_maze_ing.py config.txt
make debug          # same, under pdb
make lint           # flake8 + mypy (subject flags)
make lint-strict    # flake8 + mypy --strict
make build          # rebuild mazegen-1.0.0-py3-none-any.whl at the root
make clean          # remove caches and build artefacts
```

Direct use:

```bash
python3 a_maze_ing.py config.txt
python3 a_maze_ing.py config.txt --no-visualize   # only write the file
```

Interactive menu:

| Key | Action |
|-----|--------|
| 1 | Re-generate a new maze (new random seed, output file rewritten) |
| 2 | Show / hide the shortest path |
| 3 | Rotate the wall colours |
| 4 | Rotate the "42" colours |
| 5 | Quit (Ctrl-C / Ctrl-D also quit cleanly) |

Every error (missing file, bad syntax, bad value, impossible parameters,
unwritable output) prints a clear message and exits with code 1, never a
traceback.

## Configuration file

One `KEY=VALUE` per line, lines starting with `#` are comments.

```text
# A-Maze-ing default configuration
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=19,14
OUTPUT_FILE=maze.txt
PERFECT=False
SEED=42
```

| Key | Mandatory | Meaning |
|-----|-----------|---------|
| `WIDTH`, `HEIGHT` | yes | size in cells, 2 to 200 (3+ when `PERFECT=False`) |
| `ENTRY`, `EXIT` | yes | `x,y` cells (`(x,y)` also accepted), inside the grid, different, not on the "42" |
| `OUTPUT_FILE` | yes | output file path |
| `PERFECT` | yes | `True` / `False` |
| `SEED` | no | integer seed; same seed = same maze. Omitted = random |

`EXIT_COORD` is accepted as an alias of `EXIT`. Unknown or duplicate keys are
rejected.

Output file: one hex digit per cell (bit 0 = N, 1 = E, 2 = S, 3 = W, 1 =
closed), one row per line, an empty line, then entry, exit and the shortest
path (`N/E/S/W`).

## Maze generation algorithm

1. The "42" cells are reserved as fully closed cells in the centre (the centre
   cell itself stays open).
2. Randomized depth-first search with an explicit stack (iterative
   backtracker) carves a spanning tree from the entry: this is the perfect
   maze.
3. `PERFECT=False` only: *braiding*. For every dead-end, one closed wall is
   opened (preferably toward another dead-end). Each opening creates a loop.
   An opening is undone if it would create a 3x3 open area. On very small
   grids extra walls are opened until there are at least two loops.
4. Breadth-first search gives the shortest path.

Why: the backtracker is short, easy to explain, always fully connected and
gives long winding corridors; braiding turns it into a Pac-Man board with no
dead-end while keeping corridors at most 2 cells wide. The provided
`maze_analyzer.py` reports "PERFECT maze" for `PERFECT=True` and
"Pac-Man-USABLE ... bonus-grade" with `--max-dead-ends 0` for `PERFECT=False`.

## Reusable module (`mazegen`)

`mazegen.py` is standalone (standard library only) and is packaged as
`mazegen-1.0.0-py3-none-any.whl` at the repository root. Rebuild it from the
sources in a virtualenv:

```bash
python3 -m venv venv && . venv/bin/activate
pip install build
python3 -m build --wheel --outdir .
pip install mazegen-1.0.0-py3-none-any.whl
```

Usage:

```python
from mazegen import MazeGenerator

gen = MazeGenerator(width=20, height=15, seed=42)   # custom size and seed
gen.generator(x=0, y=0, perfect=False)              # start cell, mode

grid = gen.grid                     # list of rows of int wall masks
print(gen.to_hex_lines())           # same grid as hex strings
print(gen.pattern_cells)            # cells of the "42"
path = gen.find_short_path((0, 0), (19, 14))        # "EESSE..." solution
```

Each `grid[y][x]` is an integer: bit 1 = North, 2 = East, 4 = South,
8 = West, a set bit means a closed wall.

## Team and project management

- **okahrama**: maze generation, 42 pattern, integration, debugging.
- **btop**: configuration parsing and terminal visualization.

Planning: parse/validate the configuration, generate and export a perfect
maze, add the visualizer, then the 42 pattern and the Pac-Man mode. The
Pac-Man rules (no 3x3 area, loops, few dead-ends) took longer than expected;
replacing random wall removal by braiding solved them. Splitting parsing,
generation, writing and display into modules worked well; more automated
tests on many sizes and seeds could still be added.

Tools: Python, Git, flake8, mypy, setuptools/build, the provided
`maze_analyzer.py`.

## Resources

- [Python documentation](https://docs.python.org/3/)
- [Maze generation algorithms (Wikipedia)](https://en.wikipedia.org/wiki/Maze_generation_algorithm)
- [Jamis Buck - Maze generation algorithm recap](https://weblog.jamisbuck.org/2011/2/7/maze-generation-algorithm-recap)
- [Depth-first search](https://en.wikipedia.org/wiki/Depth-first_search),
  [Breadth-first search](https://en.wikipedia.org/wiki/Breadth-first_search)
- [Python packaging guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/)

### AI usage

ChatGPT/Codex and Claude were used to explain Python concepts (dataclasses,
type hints, packaging), to review the configuration parser, to suggest the
braiding approach for the Pac-Man mode and to help write this README. Every
suggestion was read, tested with `maze_analyzer.py` and adapted by the team.
