"""Read, parse and validate the ``KEY=VALUE`` configuration file."""

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

# Mandatory keys of the subject. EXIT_COORD is accepted as an alias of EXIT.
REQUIRED_KEYS = ("WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE",
                 "PERFECT")
OPTIONAL_KEYS = ("SEED",)
ALIASES: Dict[str, str] = {"EXIT_COORD": "EXIT"}
MAX_SIZE = 200      # keeps generation and terminal display reasonable


class ConfigError(Exception):
    """Raised when the configuration file is missing or invalid."""


@dataclass
class MazeConfig:
    """Validated settings used to generate one maze.

    Attributes:
        width: Number of columns.
        height: Number of rows.
        entry: Entry cell ``(x, y)``.
        exit_coord: Exit cell ``(x, y)``.
        output_file: Path of the hexadecimal output file.
        perfect: True for a perfect maze, False for a Pac-Man board.
        seed: Random seed, or None for a random maze.
    """

    width: int
    height: int
    entry: Tuple[int, int]
    exit_coord: Tuple[int, int]
    output_file: str
    perfect: bool
    seed: Optional[int] = None


def read_pairs(file_path: str) -> Dict[str, str]:
    """Read the file and return its ``KEY -> VALUE`` pairs.

    Empty lines and lines starting with ``#`` are ignored.

    Raises:
        ConfigError: On unreadable file, bad syntax or duplicate key.
    """
    values: Dict[str, str] = {}
    try:
        with open(file_path, encoding="utf-8") as config_file:
            for number, raw in enumerate(config_file, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    raise ConfigError(
                        f"line {number}: expected KEY=VALUE, got '{line}'")
                key, value = (part.strip() for part in line.split("=", 1))
                key = ALIASES.get(key.upper(), key.upper())
                if not key:
                    raise ConfigError(f"line {number}: empty key")
                if key in values:
                    raise ConfigError(f"line {number}: duplicate key {key}")
                values[key] = value
    except FileNotFoundError as error:
        raise ConfigError(f"config file not found: {file_path}") from error
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"cannot read config file: {error}") from error
    return values


def parse_config(file_path: str) -> MazeConfig:
    """Parse and validate the configuration file.

    Args:
        file_path: Path of the configuration file.

    Returns:
        A validated :class:`MazeConfig`.

    Raises:
        ConfigError: With a clear message for any invalid setting.
    """
    values = read_pairs(file_path)
    missing = [key for key in REQUIRED_KEYS if key not in values]
    if missing:
        raise ConfigError(f"missing mandatory key(s): {', '.join(missing)}")
    unknown = set(values) - set(REQUIRED_KEYS) - set(OPTIONAL_KEYS)
    if unknown:
        raise ConfigError(f"unknown key(s): {', '.join(sorted(unknown))}")

    width = _parse_int("WIDTH", values["WIDTH"])
    height = _parse_int("HEIGHT", values["HEIGHT"])
    if not (2 <= width <= MAX_SIZE and 2 <= height <= MAX_SIZE):
        raise ConfigError(
            f"WIDTH and HEIGHT must be between 2 and {MAX_SIZE}")
    entry = _parse_coordinate("ENTRY", values["ENTRY"])
    exit_coord = _parse_coordinate("EXIT", values["EXIT"])
    for name, (x, y) in (("ENTRY", entry), ("EXIT", exit_coord)):
        if not (0 <= x < width and 0 <= y < height):
            raise ConfigError(
                f"{name} ({x},{y}) is outside the {width}x{height} maze")
    if entry == exit_coord:
        raise ConfigError("ENTRY and EXIT must be different cells")
    output_file = values["OUTPUT_FILE"]
    if not output_file:
        raise ConfigError("OUTPUT_FILE must not be empty")
    perfect = _parse_bool("PERFECT", values["PERFECT"])
    if not perfect and (width < 3 or height < 3):
        raise ConfigError("PERFECT=False needs at least a 3x3 maze to "
                          "offer two independent routes")
    seed: Optional[int] = None
    if values.get("SEED"):
        seed = _parse_int("SEED", values["SEED"])
    return MazeConfig(
        width=width,
        height=height,
        entry=entry,
        exit_coord=exit_coord,
        output_file=output_file,
        perfect=perfect,
        seed=seed,
    )


def _parse_int(name: str, value: str) -> int:
    """Convert ``value`` to int or raise a ConfigError naming the key."""
    try:
        return int(value)
    except ValueError as error:
        raise ConfigError(
            f"{name} must be an integer, got '{value}'") from error


def _parse_coordinate(name: str, value: str) -> Tuple[int, int]:
    """Parse ``x,y`` (parentheses allowed) into a tuple of two ints."""
    parts = value.strip().strip("()").split(",")
    if len(parts) != 2:
        raise ConfigError(f"{name} must look like x,y - got '{value}'")
    return (_parse_int(name, parts[0].strip()),
            _parse_int(name, parts[1].strip()))


def _parse_bool(name: str, value: str) -> bool:
    """Parse True/False (case-insensitive, also 1/0, yes/no)."""
    normalized = value.strip().lower()
    if normalized in ("true", "1", "yes"):
        return True
    if normalized in ("false", "0", "no"):
        return False
    raise ConfigError(f"{name} must be True or False, got '{value}'")
