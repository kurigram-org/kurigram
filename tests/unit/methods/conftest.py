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
"""A real client whose sessions send nothing.

`session_probe_factory` builds a client whose sessions raise the given errors one per query, then
answer with one canned response, and record every query with the settings it went out with, and
every session the client asked for.
"""

from __future__ import annotations as _annotations

import base64
import struct
from collections import deque
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final, Protocol

import pytest

from pyrogram import Client, raw

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Sequence

    from pyrogram.errors import RPCError


INLINE_MESSAGE_DC_ID: Final[int] = 4

# The Bot API packs `inline_message_id` as unpadded url-safe base64 of `<iqq`: DC, message id,
#  access hash. Packed here from that layout rather than by the code under test.
INLINE_MESSAGE_ID: Final[str] = (
    base64.urlsafe_b64encode(struct.pack("<iqq", INLINE_MESSAGE_DC_ID, 42, 7)).decode().rstrip("=")
)

RAW_INLINE_MESSAGE_ID: Final[raw.types.InputBotInlineMessageID] = raw.types.InputBotInlineMessageID(
    dc_id=INLINE_MESSAGE_DC_ID,
    id=42,
    access_hash=7,
)


@dataclass(frozen=True, slots=True)
class InvokeSettings:
    """The four settings `Client.invoke` hands every session call."""

    retries: int
    timeout: float
    sleep_threshold: float
    retry_delay: float


# No value equals its `Session` default, so a query sent without the client's own settings shows.
CLIENT_SETTINGS: Final[InvokeSettings] = InvokeSettings(
    retries=3,
    timeout=7.5,
    sleep_threshold=42,
    retry_delay=0.25,
)


@dataclass(frozen=True, slots=True)
class SentQuery:
    """A query as `FakeSession` received it: its wire bytes and the settings it went out with.

    Bytes, because `TLObject.__eq__` never compares the type: `InputUserSelf() == InputUser(user_id=7,
    access_hash=0)` is `True`, so a query-to-query assert passes with the user dropped.
    """

    query: bytes
    settings: InvokeSettings


class FakeSession:
    """Records every query as a `SentQuery`, raises `errors` one per query, then answers `response`.

    Every setting is a required keyword, as `Client.invoke` passes them, so a caller dropping one fails.
    """

    def __init__(
        self,
        response: raw.core.TLObject | bool,
        *,
        errors: Sequence[RPCError],
    ) -> None:
        self._response = response
        self._errors = deque(errors)
        self._sent: list[SentQuery] = []

    @property
    def sent(self) -> Sequence[SentQuery]:
        return self._sent

    async def invoke(
        self,
        query: raw.core.TLObject,
        *,
        retries: int,
        timeout: float,
        sleep_threshold: float,
        retry_delay: float,
    ) -> raw.core.TLObject | bool:
        settings = InvokeSettings(
            retries=retries,
            timeout=timeout,
            sleep_threshold=sleep_threshold,
            retry_delay=retry_delay,
        )

        sent_query = SentQuery(
            query=query.write(),
            settings=settings,
        )

        self._sent.append(sent_query)

        if self._errors:
            raise self._errors.popleft()

        return self._response


@dataclass(frozen=True, slots=True)
class SessionProbe:
    """A real client, the `FakeSession` behind all its sessions, and the `(dc_id, is_media)` asked for."""

    client: Client
    session: FakeSession
    requested_sessions: list[tuple[int, bool]] = field(default_factory=list)


class SessionProbeFactory(Protocol):
    async def __call__(
        self,
        response: raw.core.TLObject | bool,
        /,
        *,
        errors: Sequence[RPCError] = (),
    ) -> SessionProbe: ...


@pytest.fixture
async def session_probe_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncGenerator[SessionProbeFactory]:
    clients: list[Client] = []

    async def session_probe(
        response: raw.core.TLObject | bool,
        /,
        *,
        errors: Sequence[RPCError] = (),
    ) -> SessionProbe:
        client = Client(
            name="session_probe",
            in_memory=True,
            retries=CLIENT_SETTINGS.retries,
            timeout=CLIENT_SETTINGS.timeout,
            sleep_threshold=CLIENT_SETTINGS.sleep_threshold,
            retry_delay=CLIENT_SETTINGS.retry_delay,
        )

        probe = SessionProbe(
            client=client,
            session=FakeSession(
                response,
                errors=errors,
            ),
        )

        async def get_session(
            dc_id: int,
            *,
            is_media: bool,
        ) -> FakeSession:
            probe.requested_sessions.append((dc_id, is_media))

            return probe.session

        async def resolve_peer(peer_id: int | str) -> raw.types.InputUser:
            return raw.types.InputUser(
                user_id=int(peer_id),
                access_hash=0,
            )

        monkeypatch.setattr(client, "session", probe.session)
        monkeypatch.setattr(client, "is_connected", True)
        monkeypatch.setattr(client, "get_session", get_session)
        monkeypatch.setattr(client, "resolve_peer", resolve_peer)

        await client.storage.open()

        clients.append(client)

        return probe

    yield session_probe

    for client in clients:
        await client.storage.close()
