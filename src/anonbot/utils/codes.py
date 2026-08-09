"""Short public identifiers (deep-link slugs and thread codes).

The alphabet excludes visually ambiguous characters (0/O, 1/l/I) so codes can
be read out loud or typed by hand.
"""

from __future__ import annotations

import secrets
from collections.abc import Awaitable, Callable

ALPHABET = "abcdefghijkmnpqrstuvwxyz23456789"
CODE_LENGTH = 6
_MAX_ATTEMPTS = 12


def generate_code(length: int = CODE_LENGTH) -> str:
    """Generate a cryptographically random code of ``length`` characters."""
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def is_valid_code(value: str, length: int = CODE_LENGTH) -> bool:
    return len(value) == length and all(char in ALPHABET for char in value)


async def generate_unique_code(
    exists: Callable[[str], Awaitable[bool]], length: int = CODE_LENGTH
) -> str:
    """Generate a code that is not taken yet, retrying on collision."""
    for _ in range(_MAX_ATTEMPTS):
        code = generate_code(length)
        if not await exists(code):
            return code
    raise RuntimeError("could not generate a unique code; increase CODE_LENGTH")
