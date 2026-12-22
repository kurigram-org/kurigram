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
"""A client answering every request with one canned answer."""

from __future__ import annotations as _annotations

from typing import TYPE_CHECKING, Protocol

import pytest

from pyrogram import Client, raw

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject


class AnsweringClient(Protocol):
    """Builds a client whose every request gets this answer."""

    def __call__(self, answer: TLObject | list[TLObject], /) -> Client: ...


@pytest.fixture
def answering_client(monkeypatch: pytest.MonkeyPatch) -> AnsweringClient:
    def client_answering_with(answer: TLObject | list[TLObject], /) -> Client:
        client = Client(
            name="answering",
            in_memory=True,
        )

        async def invoke(query: TLObject) -> TLObject | list[TLObject]:
            return answer

        async def resolve_peer(peer_id: int | str) -> raw.types.InputPeerChannel:
            return raw.types.InputPeerChannel(
                channel_id=1,
                access_hash=0,
            )

        monkeypatch.setattr(client, "invoke", invoke)
        monkeypatch.setattr(client, "resolve_peer", resolve_peer)
        return client

    return client_answering_with
