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


from __future__ import annotations as _annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import raw, types
from pyrogram.errors import MediaEmpty, MessageNotModified, RPCError
from ..conftest import (
    CLIENT_SETTINGS,
    INLINE_MESSAGE_DC_ID,
    INLINE_MESSAGE_ID,
    RAW_INLINE_MESSAGE_ID,
    SentQuery,
)

if TYPE_CHECKING:
    from ..conftest import SessionProbeFactory


_PHOTO_URL: Final[str] = "https://example.com/photo.jpg"

_SENT_EDIT: Final[SentQuery] = SentQuery(
    query=raw.functions.messages.EditInlineBotMessage(
        id=RAW_INLINE_MESSAGE_ID,
        media=raw.types.InputMediaPhotoExternal(
            url=_PHOTO_URL,
        ),
        message="",
    ).write(),
    settings=CLIENT_SETTINGS,
)


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Every `asyncio.sleep` delay the test asked for, none of them actually waited."""
    recorded: list[float] = []
    sleep = asyncio.sleep

    async def record_sleep(seconds: float) -> None:
        recorded.append(seconds)

        await sleep(0)

    monkeypatch.setattr(asyncio, "sleep", record_sleep)

    return recorded


async def test_edit_goes_to_the_inline_message_dc_with_the_client_settings(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(True)

    result = await probe.client.edit_inline_media(
        INLINE_MESSAGE_ID,
        types.InputMediaPhoto(_PHOTO_URL),
    )

    assert result is True
    assert probe.requested_sessions == [(INLINE_MESSAGE_DC_ID, True)]
    assert probe.session.sent == [_SENT_EDIT]


# `MediaEmpty` comes from a server race, so only it waits a second before the next try,
#  and every other RPC error logs a warning instead.
@pytest.mark.parametrize(
    ("error", "expected_sleeps", "expected_warnings"),
    [
        pytest.param(MediaEmpty(), [1], 0, id="media-empty"),
        pytest.param(MessageNotModified(), [], 1, id="other-rpc-error"),
    ],
)
async def test_an_rpc_error_is_retried_once_the_next_try_succeeds(
    session_probe_factory: SessionProbeFactory,
    sleeps: list[float],
    caplog: pytest.LogCaptureFixture,
    *,
    error: RPCError,
    expected_sleeps: list[float],
    expected_warnings: int,
) -> None:
    probe = await session_probe_factory(
        True,
        errors=[error],
    )

    result = await probe.client.edit_inline_media(
        INLINE_MESSAGE_ID,
        types.InputMediaPhoto(_PHOTO_URL),
    )

    assert result is True
    assert probe.session.sent == [_SENT_EDIT, _SENT_EDIT]
    assert sleeps == expected_sleeps
    retry_warning = (
        "pyrogram.methods.messages.edit_inline_media",
        logging.WARNING,
        f"Retrying the inline media edit after {error}",
    )

    assert caplog.record_tuples == [retry_warning] * expected_warnings


@pytest.mark.parametrize(
    "error_type",
    [
        pytest.param(MediaEmpty, id="media-empty"),
        pytest.param(MessageNotModified, id="other-rpc-error"),
    ],
)
@pytest.mark.usefixtures("sleeps")
async def test_an_rpc_error_on_every_try_is_raised_after_three_tries(
    session_probe_factory: SessionProbeFactory,
    *,
    error_type: type[RPCError],
) -> None:
    probe = await session_probe_factory(
        True,
        errors=[error_type() for _ in range(3)],
    )

    with pytest.raises(error_type):
        await probe.client.edit_inline_media(
            INLINE_MESSAGE_ID,
            types.InputMediaPhoto(_PHOTO_URL),
        )

    assert probe.session.sent == [_SENT_EDIT, _SENT_EDIT, _SENT_EDIT]
