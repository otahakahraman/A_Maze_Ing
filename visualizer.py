"""Interactive terminal (ASCII + ANSI colours) display of a maze.

Controls: 1 = new maze, 2 = show/hide shortest path, 3 = change wall
colour, 4 = change "42" colour, 5 = quit.
"""

import sys
from dataclasses import dataclass, field
from typing import Callable, List, Set, Tuple
import os

Cell = Tuple[int, int]

NORTH, EAST, SOUTH, WEST = 1, 2, 4, 8

RESET = "\033[0m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

WALL_COLORS: List[str] = [WHITE, CYAN, GREEN, YELLOW, BLUE, MAGENTA, RED]
PATTERN_COLORS: List[str] = [CYAN, MAGENTA, YELLOW, GREEN, BLUE, WHITE]
MOVES = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}


@dataclass
class MazeView:
    """Everything the visualizer needs to draw one maze.

    Attributes:
        grid: Rows of integer wall masks.
        entry: Entry cell ``(x, y)``.
        exit_coord: Exit cell ``(x, y)``.
        path: Shortest path as N/E/S/W letters.
        pattern: Cells of the "42" pattern.
        seed: Seed used to build this maze.
    """

    grid: List[List[int]]
    entry: Cell
    exit_coord: Cell
    path: str
    pattern: Set[Cell] = field(default_factory=set)
    seed: int = 0


def path_to_coordinates(entry: Cell, path_str: str) -> Set[Cell]:
    """Convert a N/E/S/W path string into the set of visited cells."""
    x, y = entry
    coords: Set[Cell] = {entry}
    for step in path_str:
        dx, dy = MOVES.get(step, (0, 0))
        x, y = x + dx, y + dy
        coords.add((x, y))
    return coords


def render_maze(view: MazeView, show_path: bool = False,
                wall_color: str = WHITE,
                pattern_color: str = CYAN) -> str:
    """Return the maze as a coloured multi-line string.

    Args:
        view: Maze to draw.
        show_path: Draw the shortest path when True.
        wall_color: ANSI colour of the walls.
        pattern_color: ANSI colour used to fill the "42" cells.
    """
    grid = view.grid
    height, width = len(grid), len(grid[0])
    on_path = path_to_coordinates(view.entry, view.path) if show_path \
        else set()

    def wall(text: str) -> str:
        return f"{wall_color}{text}{RESET}"

    lines: List[str] = []
    for y in range(height):
        top, mid = "", ""
        for x in range(width):
            cell = grid[y][x]
            top += wall("+") + (wall("---") if cell & NORTH else "   ")
            mid += wall("|") if cell & WEST else " "
            if (x, y) == view.entry:
                mid += f"{GREEN}\033[1m E {RESET}"
            elif (x, y) == view.exit_coord:
                mid += f"{RED}\033[1m X {RESET}"
            elif (x, y) in view.pattern:
                mid += f"{pattern_color}███{RESET}"
            elif (x, y) in on_path:
                mid += f"{YELLOW} ● {RESET}"
            else:
                mid += "   "
        top += wall("+")
        mid += wall("|") if grid[y][width - 1] & EAST else " "
        lines += [top, mid]
    bottom = ""
    for x in range(width):
        bottom += wall("+") + (wall("---") if grid[height - 1][x] & SOUTH
                               else "   ")
    lines.append(bottom + wall("+"))
    return "\n".join(lines)


def interactive_loop(view: MazeView,
                     regenerate: Callable[[], MazeView]) -> None:
    """Draw the maze and react to the user's choices until quit.

    Args:
        view: First maze to display.
        regenerate: Called on choice 1; returns a newly generated maze.
    """
    show_path = False
    wall_index = 0
    pattern_index = 0

    message = ""
    if not view.pattern:
        message = ("Error: maze too small to draw the '42' pattern, "
                   "pattern omitted.")

    while True:
        if sys.stdout.isatty():
            os.system("clear")

        print(render_maze(view, show_path, WALL_COLORS[wall_index],
                          PATTERN_COLORS[pattern_index]))
        print(f"\nseed: {view.seed}   path length: {len(view.path)}"
              f"   {message}")
        print("=== A-Maze-ing ===")
        print("1. Re-generate a new maze")
        print("2. Show / Hide the shortest path")
        print("3. Rotate the wall colours")
        print("4. Rotate the '42' colours")
        print("5. Quit")

        message = ""

        try:
            choice = input("Choice? (1-5): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            return

        if choice == "1":
            try:
                view = regenerate()
                if not view.pattern:
                    message = ("Error: maze too small to draw the '42' "
                               "pattern, pattern omitted.")
            except (ValueError, OSError) as error:
                message = f"Error: {error}"

        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            wall_index = (wall_index + 1) % len(WALL_COLORS)
        elif choice == "4":
            pattern_index = (pattern_index + 1) % len(PATTERN_COLORS)
        elif choice == "5":
            print("Bye!")
            return
        else:
            message = f"Unknown choice '{choice}'"
