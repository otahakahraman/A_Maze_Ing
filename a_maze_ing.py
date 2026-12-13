"""A-Maze-ing entry point.

Usage::

    python3 a_maze_ing.py config.txt [--no-visualize]

Reads the config, generates the maze, writes it to OUTPUT_FILE and opens
the interactive terminal display.
"""

import argparse
import random
import sys
from typing import Optional

from config_parser import ConfigError, MazeConfig, parse_config
from mazegen import MazeGenerator
from output_writer import write_maze_to_file
from visualizer import MazeView, interactive_loop


def build_maze(config: MazeConfig, seed: Optional[int]) -> MazeView:
    """Generate a maze, write it to the output file and return it.

    Args:
        config: Validated configuration.
        seed: Seed to use (None = random).

    Raises:
        ValueError: If the maze cannot be built (e.g. entry on "42").
        OSError: If the output file cannot be written.
    """
    gen = MazeGenerator(config.width, config.height, seed)
    gen.generator(config.entry[0], config.entry[1], config.perfect)
    if config.exit_coord in gen.pattern_cells:
        raise ValueError(
            f"EXIT {config.exit_coord} is on the '42' pattern")
    path = gen.find_short_path(config.entry, config.exit_coord)
    write_maze_to_file(config.output_file, gen.grid, config.entry,
                       config.exit_coord, path)
    return MazeView(gen.grid, config.entry, config.exit_coord, path,
                    gen.pattern_cells, gen.seed)


def main() -> int:
    """Run the program and return the process exit code."""
    parser = argparse.ArgumentParser(description="A-Maze-ing generator")
    parser.add_argument("config_file", help="path of the config file")
    parser.add_argument("--no-visualize", action="store_true",
                        help="only write the output file")
    args = parser.parse_args()
    try:
        config = parse_config(args.config_file)
        view = build_maze(config, config.seed)
    except ConfigError as error:
        print(f"Config error: {error}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Maze written to '{config.output_file}'.")
    if not args.no_visualize:
        interactive_loop(
            view, lambda: build_maze(config, random.randrange(1 << 30)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)
    except Exception as error:      # last safety net: never a traceback
        print(f"Unexpected error: {error}", file=sys.stderr)
        sys.exit(1)
