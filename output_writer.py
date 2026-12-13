"""Write a generated maze to the output file (subject hex format)."""

from typing import List, Tuple


def write_maze_to_file(file_path: str, grid: List[List[int]],
                       entry: Tuple[int, int], exit_coord: Tuple[int, int],
                       path: str) -> None:
    """Write the grid, an empty line, entry, exit and shortest path.

    Each cell is one hexadecimal digit (bit 0 = N, 1 = E, 2 = S, 3 = W,
    a set bit means the wall is closed). Every line ends with ``\\n``.

    Args:
        file_path: Destination file (overwritten).
        grid: Rows of integer wall masks.
        entry: Entry cell ``(x, y)``.
        exit_coord: Exit cell ``(x, y)``.
        path: Shortest path as N/E/S/W letters.

    Raises:
        OSError: If the file cannot be written.
    """
    with open(file_path, "w", encoding="utf-8") as out:
        for row in grid:
            out.write("".join(f"{cell:x}" for cell in row) + "\n")
        out.write("\n")
        out.write(f"{entry[0]},{entry[1]}\n")
        out.write(f"{exit_coord[0]},{exit_coord[1]}\n")
        out.write(f"{path}\n")
