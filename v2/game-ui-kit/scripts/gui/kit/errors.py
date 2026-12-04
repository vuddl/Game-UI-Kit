"""One error type for everything the CLI reports as a single JSON line.

Exit codes (design 4.1): 0 done; 1 wrong usage/input; 2 a gate blocks;
3 waiting for the user; 4 waiting for the model; 5 wrong role/stage.
"""

from __future__ import annotations

EXIT_OK, EXIT_USAGE, EXIT_GATE, EXIT_USER, EXIT_MODEL, EXIT_ROLE = 0, 1, 2, 3, 4, 5


class GuiError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = EXIT_USAGE, **extra):
        super().__init__(message)
        self.code = code
        self.message = message
        self.exit_code = exit_code
        self.extra = extra

    def payload(self) -> dict:
        return {"ok": False, "code": self.code, "message": self.message, **self.extra}
