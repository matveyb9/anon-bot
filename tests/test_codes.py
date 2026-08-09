from __future__ import annotations

import pytest

from anonbot.utils.codes import ALPHABET, generate_code, generate_unique_code, is_valid_code


def test_generated_code_has_requested_shape() -> None:
    code = generate_code()
    assert len(code) == 6
    assert set(code) <= set(ALPHABET)
    assert is_valid_code(code)


@pytest.mark.parametrize("value", ["", "abc", "abcdefg", "ABCDEF", "abcde0", "abcd l"])
def test_invalid_codes_are_rejected(value: str) -> None:
    assert not is_valid_code(value)


def test_alphabet_excludes_ambiguous_characters() -> None:
    assert not set("0O1lI") & set(ALPHABET)


async def test_unique_code_retries_on_collision() -> None:
    seen: list[str] = []

    async def exists(code: str) -> bool:
        seen.append(code)
        return len(seen) < 3

    code = await generate_unique_code(exists)
    assert len(seen) == 3
    assert code == seen[-1]


async def test_unique_code_gives_up_eventually() -> None:
    async def always_exists(code: str) -> bool:
        return True

    with pytest.raises(RuntimeError):
        await generate_unique_code(always_exists)
