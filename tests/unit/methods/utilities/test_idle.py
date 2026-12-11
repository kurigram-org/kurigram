#  Kurigram - Telegram MTProto API Client Library for Python
#
#  Copyright (C) 2017-present Dan <https://github.com/delivrance>
#  Copyright (C) 2024-present KurimuzonAkuma <https://github.com/KurimuzonAkuma>
#
#  This file is part of Kurigram.
#
#  Kurigram is free software: you can redistribute it and/or modify
#  it under the terms of the GNU Lesser General Public License as published
#  by the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  Kurigram is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#  GNU Lesser General Public License for more details.
#
#  You should have received a copy of the GNU Lesser General Public License
#  along with Kurigram. If not, see <https://www.gnu.org/licenses/>.


"""`idle()` hands the signal handlers back to whoever installed them.

The handler it installs closes over the loop `idle()` ran on, and `run()` closes that loop
when it returns. A signal arriving afterwards used to run a handler that raised
`RuntimeError: Event loop is closed` out of the signal handler itself.
"""

from __future__ import annotations as _annotations

import asyncio
import signal
from importlib import import_module
from signal import SIGABRT, SIGINT, SIGTERM
from typing import TYPE_CHECKING, Final

from pyrogram import idle

if TYPE_CHECKING:
    import pytest

_WATCHED: Final[tuple[signal.Signals, ...]] = (SIGINT, SIGTERM, SIGABRT)
_idle_module = import_module("pyrogram.methods.utilities.idle")


async def test_idle_restores_every_handler_it_replaced() -> None:
    before = {number: signal.getsignal(number) for number in _WATCHED}

    idling = asyncio.create_task(idle())

    # Nothing announces that `idle()` has installed them, and it only does so once it has
    #  the running loop, which is after this task first yields.
    while signal.getsignal(SIGINT) is before[SIGINT]:  # noqa: ASYNC110
        await asyncio.sleep(0)

    installed = {number: signal.getsignal(number) for number in _WATCHED}

    # What a Ctrl+C does: the handler `idle()` installed wakes it up.
    signal.raise_signal(SIGINT)
    await asyncio.wait_for(idling, 1)

    for number, handler in before.items():
        if handler is None:
            assert installed[number] is None
        else:
            assert installed[number] is not handler
    assert {number: signal.getsignal(number) for number in _WATCHED} == before


async def test_idle_handles_signal_during_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    before = {number: signal.getsignal(number) for number in _WATCHED}

    def install(number, handler):
        previous = signal.signal(number, handler)
        if number == SIGINT and handler is not before[SIGINT]:
            signal.raise_signal(SIGINT)
            signal.raise_signal(SIGINT)
        return previous

    monkeypatch.setattr(_idle_module, "set_signal", install)
    try:
        await asyncio.wait_for(idle(), 1)
        assert {number: signal.getsignal(number) for number in _WATCHED} == before
    finally:
        for number, handler in before.items():
            if handler is not None:
                signal.signal(number, handler)


async def test_idle_preserves_native_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    handlers = {SIGINT: signal.SIG_DFL, SIGTERM: signal.SIG_DFL, SIGABRT: None}
    before = handlers.copy()

    def install(number, handler):
        if handler is None:
            raise TypeError("signal handler cannot be None")
        previous = handlers[number]
        handlers[number] = handler
        return previous

    monkeypatch.setattr(_idle_module, "getsignal", handlers.__getitem__)
    monkeypatch.setattr(_idle_module, "set_signal", install)
    idling = asyncio.create_task(idle())
    await asyncio.sleep(0)
    stop = handlers[SIGTERM]
    assert callable(stop)
    stop(SIGTERM, None)
    await asyncio.wait_for(idling, 1)

    assert handlers == before
