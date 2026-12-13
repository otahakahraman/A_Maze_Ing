"""Standalone, reusable maze generator (the ``mazegen`` package).

Basic use::

    from mazegen import MazeGenerator

    gen = MazeGenerator(width=20, height=15, seed=42)
    gen.generator(x=0, y=0, perfect=True)
    grid = gen.grid                                 # list of rows of ints
    path = gen.find_short_path((0, 0), (19, 14))    # e.g. "EESSWN..."

Each cell of ``grid`` is an integer wall mask: bit 1 = North, 2 = East,
4 = South, 8 = West. A set bit means the wall is closed. Cells equal to
``0xF`` that belong to ``gen.pattern_cells`` draw the "42" pattern.

``perfect=True`` builds a perfect maze (exactly one path between any two
cells). ``perfect=False`` builds a braided, Pac-Man-like board: fully
connected, with many loops and (almost) no dead-end. Neither mode ever
leaves a 3x3 fully open area.
"""

import random
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

Cell = Tuple[int, int]

BIT: Dict[str, int] = {"N": 1, "E": 2, "S": 4, "W": 8}
OPPOSITE: Dict[str, str] = {"N": "S", "E": "W", "W": "E", "S": "N"}
DX_DY: Dict[str, Tuple[int, int]] = {
    "N": (0, -1),
    "S": (0, 1),
    "E": (1, 0),
    "W": (-1, 0),
}
ALL_WALLS: int = 0xF

# 1 = fully closed cell. Drawn as "4" (left) and "2" (right).
PATTERN_42: List[List[int]] = [
    [1, 0, 0, 0, 1, 1, 1],
    [1, 0, 0, 0, 0, 0, 1],
    [1, 1, 1, 0, 1, 1, 1],
    [0, 0, 1, 0, 1, 0, 0],
    [0, 0, 1, 0, 1, 1, 1],
]


class MazeGenerator:
    """Generate a maze on a ``width`` x ``height`` grid.

    Args:
        width: Number of columns (cells).
        height: Number of rows (cells).
        seed: Random seed; the same seed always gives the same maze.
            ``None`` picks a random seed.

    Attributes:
        grid: Rows of integer wall masks (see module docstring).
        seed: The seed actually used.
        pattern_cells: Cells used by the "42" pattern (empty if too small).
    """

    def __init__(self, width: int, height: int,
                 seed: Optional[int] = None) -> None:
        """Create an empty maze where every wall is closed."""
        if width < 1 or height < 1:
            raise ValueError("width and height must be positive")
        self.width: int = width
        self.height: int = height
        self.seed: int = (seed if seed is not None
                          else random.randrange(1 << 30))
        self.rng: random.Random = random.Random(self.seed)
        self.grid: List[List[int]] = [
            [ALL_WALLS for _ in range(width)] for _ in range(height)
        ]
        self.visited: List[List[bool]] = [
            [False for _ in range(width)] for _ in range(height)
        ]
        self.pattern_cells: Set[Cell] = set()

    # ------------------------------------------------------------------ #
    # Small helpers
    # ------------------------------------------------------------------ #
    def inside(self, x: int, y: int) -> bool:
        """Return True if ``(x, y)`` is inside the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def get_neighbours(self, x: int, y: int) -> List[Cell]:
        """Return in-grid neighbours of ``(x, y)`` not visited yet."""
        return [c for c in self.get_all_neighbours(x, y)
                if not self.visited[c[1]][c[0]]]

    def get_open_neighbours(self, x: int, y: int) -> List[Cell]:
        """Return neighbours reachable from ``(x, y)`` (wall open)."""
        res: List[Cell] = []
        for direction, (dx, dy) in DX_DY.items():
            nx, ny = x + dx, y + dy
            if self.inside(nx, ny) and not self.grid[y][x] & BIT[direction]:
                res.append((nx, ny))
        return res

    def get_all_neighbours(self, x: int, y: int) -> List[Cell]:
        """Return every in-grid neighbour of ``(x, y)``."""
        res: List[Cell] = []
        for dx, dy in DX_DY.values():
            if self.inside(x + dx, y + dy):
                res.append((x + dx, y + dy))
        return res

    def find_direction(self, x1: int, y1: int, x2: int, y2: int) -> str:
        """Return the letter (N/E/S/W) going from cell 1 to cell 2."""
        for direction, delta in DX_DY.items():
            if delta == (x2 - x1, y2 - y1):
                return direction
        raise ValueError(f"({x1},{y1}) and ({x2},{y2}) are not neighbours")

    def carve(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Open the wall between two neighbouring cells (both sides)."""
        direction = self.find_direction(x1, y1, x2, y2)
        self.grid[y1][x1] &= ~BIT[direction]
        self.grid[y2][x2] &= ~BIT[OPPOSITE[direction]]

    def add_wall(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Close the wall between two neighbouring cells (both sides)."""
        direction = self.find_direction(x1, y1, x2, y2)
        self.grid[y1][x1] |= BIT[direction]
        self.grid[y2][x2] |= BIT[OPPOSITE[direction]]

    # ------------------------------------------------------------------ #
    # Generation
    # ------------------------------------------------------------------ #
    def apply_pattern(self) -> bool:
        """Reserve the centred "42" cells as fully closed cells.

        Returns:
            True if the pattern was placed, False if the grid is too small
            (an error message is printed in that case).
        """
        p_h = len(PATTERN_42)
        p_w = len(PATTERN_42[0])
        # +2 keeps a free corridor around the pattern.
        if self.width < p_w + 2 or self.height < p_h + 2:
            print("Error: maze too small to draw the '42' pattern, "
                  "pattern omitted.")
            return False
        # Offsets chosen so that the centre cell (w//2, h//2) stays open.
        off_x = self.width // 2 - 3
        off_y = self.height // 2 - (2 if self.height % 2 else 3)
        for py in range(p_h):
            for px in range(p_w):
                if PATTERN_42[py][px]:
                    gx, gy = off_x + px, off_y + py
                    self.grid[gy][gx] = ALL_WALLS
                    self.visited[gy][gx] = True
                    self.pattern_cells.add((gx, gy))
        return True

    def generator(self, x: int = 0, y: int = 0,
                  perfect: bool = True) -> None:
        """Build the maze with an iterative randomized depth-first search.

        Args:
            x: Start column of the search (usually the entry).
            y: Start row of the search.
            perfect: True for a perfect maze, False for a braided
                Pac-Man-like board.
        """
        self.apply_pattern()
        if (x, y) in self.pattern_cells:
            raise ValueError(f"start cell ({x},{y}) is on the '42' pattern")
        stack: List[Cell] = [(x, y)]
        self.visited[y][x] = True
        while stack:
            cx, cy = stack[-1]
            neigh = self.get_neighbours(cx, cy)
            if neigh:
                nx, ny = self.rng.choice(neigh)
                self.carve(cx, cy, nx, ny)
                self.visited[ny][nx] = True
                stack.append((nx, ny))
            else:
                stack.pop()
        if not perfect:
            self.braid()
            self.ensure_loops(2)

    def dead_ends(self) -> List[Cell]:
        """Return every non-pattern cell with exactly one opening."""
        return [(x, y) for y in range(self.height) for x in range(self.width)
                if (x, y) not in self.pattern_cells
                and len(self.get_open_neighbours(x, y)) == 1]

    def braid(self) -> None:
        """Remove dead-ends by opening one extra wall per dead-end.

        Each removal creates a loop. A wall is never opened if doing so
        would create a 3x3 fully open area.
        """
        ends = self.dead_ends()
        self.rng.shuffle(ends)
        for x, y in ends:
            if len(self.get_open_neighbours(x, y)) != 1:
                continue        # already fixed by an earlier carve
            opened = set(self.get_open_neighbours(x, y))
            options = [c for c in self.get_all_neighbours(x, y)
                       if c not in opened and c not in self.pattern_cells]
            self.rng.shuffle(options)
            # Joining two dead-ends together fixes both at once.
            options.sort(key=lambda c: len(self.get_open_neighbours(*c)) != 1)
            for nx, ny in options:
                self.carve(x, y, nx, ny)
                if self._open_3x3_near(x, y) or self._open_3x3_near(nx, ny):
                    self.add_wall(x, y, nx, ny)     # undo, try another
                else:
                    break

    def count_loops(self) -> int:
        """Return the number of independent loops (edges - cells + 1)."""
        cells = self.width * self.height - len(self.pattern_cells)
        edges = sum(len(self.get_open_neighbours(x, y))
                    for y in range(self.height)
                    for x in range(self.width)) // 2
        return edges - cells + 1

    def ensure_loops(self, minimum: int) -> None:
        """Open random walls until the maze has ``minimum`` loops.

        Only needed on very small grids, where braiding alone can leave a
        single ring. The 3x3 rule is still respected.
        """
        walls = [((x, y), (nx, ny))
                 for y in range(self.height) for x in range(self.width)
                 for nx, ny in self.get_all_neighbours(x, y)
                 if (nx, ny) > (x, y)
                 and (nx, ny) not in self.get_open_neighbours(x, y)
                 and (x, y) not in self.pattern_cells
                 and (nx, ny) not in self.pattern_cells]
        self.rng.shuffle(walls)
        for (x, y), (nx, ny) in walls:
            if self.count_loops() >= minimum:
                return
            self.carve(x, y, nx, ny)
            if self._open_3x3_near(x, y) or self._open_3x3_near(nx, ny):
                self.add_wall(x, y, nx, ny)

    def _open_3x3_near(self, x: int, y: int) -> bool:
        """Return True if a 3x3 fully open block contains ``(x, y)``."""
        for top in range(y - 2, y + 1):
            for left in range(x - 2, x + 1):
                if self._is_open_3x3(left, top):
                    return True
        return False

    def _is_open_3x3(self, left: int, top: int) -> bool:
        """Return True if the 3x3 block at ``(left, top)`` has no wall."""
        if not (self.inside(left, top) and self.inside(left + 2, top + 2)):
            return False
        for row in range(top, top + 3):
            for col in range(left, left + 3):
                cell = self.grid[row][col]
                if col < left + 2 and cell & BIT["E"]:
                    return False
                if row < top + 2 and cell & BIT["S"]:
                    return False
        return True

    # ------------------------------------------------------------------ #
    # Solution
    # ------------------------------------------------------------------ #
    def find_short_path(self, entry: Cell, exit_cell: Cell) -> str:
        """Return the shortest path as a string of N/E/S/W moves (BFS).

        Raises:
            ValueError: If the exit cannot be reached from the entry.
        """
        queue: deque[Cell] = deque([entry])
        came_from: Dict[Cell, Cell] = {}
        seen: Set[Cell] = {entry}
        while queue:
            current = queue.popleft()
            if current == exit_cell:
                break
            for nxt in self.get_open_neighbours(*current):
                if nxt not in seen:
                    seen.add(nxt)
                    came_from[nxt] = current
                    queue.append(nxt)
        if exit_cell not in seen:
            raise ValueError("no open path between entry and exit")
        moves: List[str] = []
        current = exit_cell
        while current != entry:
            before = came_from[current]
            moves.append(self.find_direction(*before, *current))
            current = before
        return "".join(reversed(moves))

    def to_hex_lines(self) -> List[str]:
        """Return the grid as hexadecimal text lines (one per row)."""
        return ["".join(f"{cell:x}" for cell in row) for row in self.grid]
