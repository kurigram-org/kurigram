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
"""A client answering every request with one canned answer, and the invites it may carry."""

from __future__ import annotations as _annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

import pytest

from pyrogram import Client, raw

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject


@dataclass(frozen=True, kw_only=True)
class InviteCase:
    """An invite Telegram may answer with, and the link the method returns for it."""

    invite: raw.base.ExportedChatInvite
    expected_link: str | None


class AnsweringClient(Protocol):
    """Builds a client whose every request gets this answer."""

    def __call__(self, answer: TLObject, /) -> Client: ...


@pytest.fixture(
    params=[
        pytest.param(
            InviteCase(
                invite=raw.types.ChatInviteExported(
                    link="https://t.me/+link",
                    admin_id=1,
                    date=1,
                ),
                expected_link="https://t.me/+link",
            ),
            id="exported",
        ),
        # Telegram's answer for a link that only takes join requests, with no link in it.
        pytest.param(
            InviteCase(
                invite=raw.types.ChatInvitePublicJoinRequests(),
                expected_link=None,
            ),
            id="public-join-requests",
        ),
    ],
)
def invite_case(request: pytest.FixtureRequest) -> InviteCase:
    return request.param


@pytest.fixture
def answering_client(monkeypatch: pytest.MonkeyPatch) -> AnsweringClient:
    def client_answering_with(answer: TLObject, /) -> Client:
        client = Client(
            name="invite_links",
            in_memory=True,
        )

        async def invoke(query: TLObject) -> TLObject:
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
