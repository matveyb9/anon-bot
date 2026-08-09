"""SIGTERM must unwind the runner so resources are released (docker stop sends it)."""

from __future__ import annotations

import asyncio
import signal

import pytest

from anonbot import runner
from anonbot.config import Settings


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT])
async def test_signal_triggers_clean_shutdown(
    monkeypatch: pytest.MonkeyPatch, sig: signal.Signals
) -> None:
    released = asyncio.Event()

    async def fake_runner(settings: Settings) -> None:
        del settings
        try:
            await asyncio.Event().wait()
        finally:
            released.set()

    monkeypatch.setattr(runner, "run_polling", fake_runner)
    settings = Settings(bot_token="123456:test", mode="polling")

    task = asyncio.create_task(runner.run_until_signal(settings))
    await asyncio.sleep(0.05)
    signal.raise_signal(sig)
    await asyncio.wait_for(task, timeout=5)

    assert released.is_set()
