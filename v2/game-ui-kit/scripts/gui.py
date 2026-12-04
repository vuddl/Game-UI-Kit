"""game-ui-kit CLI: the single entry point (design 4.1).

    py -3 <skill>/scripts/gui.py <group> <command> --kit <kit> [options]

Prints exactly one JSON line. Exit codes: 0 done; 1 wrong usage/input;
2 a gate blocks; 3 waiting for the user; 4 waiting for the model; 5 wrong
role/stage. All logic lives in the `gui` package.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gui.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
