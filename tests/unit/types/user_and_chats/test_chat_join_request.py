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

from datetime import datetime, timezone
from typing import Final

import pytest

import pyrogram
from pyrogram import raw, types

_CHAT_ID: Final[int] = 1
_USER_ID: Final[int] = 42

_ANSWER_METHODS: Final[pytest.MarkDecorator] = pytest.mark.parametrize(
    ("client_method_name", "request_method_name"),
    [
        pytest.param("approve_chat_join_request", "approve", id="approve"),
        pytest.param("decline_chat_join_request", "decline", id="decline"),
    ],
)


@pytest.fixture
def client() -> pyrogram.Client:
    return pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )


def _record_calls(
    *,
    client: pyrogram.Client,
    client_method_name: str,
    monkeypatch: pytest.MonkeyPatch,
) -> list[dict[str, int]]:
    calls: list[dict[str, int]] = []

    async def record(
        *,
        chat_id: int,
        user_id: int,
    ) -> bool:
        calls.append({"chat_id": chat_id, "user_id": user_id})
        return True

    monkeypatch.setattr(client, client_method_name, record)

    return calls


@_ANSWER_METHODS
@pytest.mark.asyncio
async def test_a_request_from_a_user_missing_from_the_update_is_answered_by_its_user_id(
    client: pyrogram.Client,
    client_method_name: str,
    request_method_name: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _record_calls(
        client=client,
        client_method_name=client_method_name,
        monkeypatch=monkeypatch,
    )

    update = raw.types.UpdateBotChatInviteRequester(
        peer=raw.types.PeerChat(chat_id=_CHAT_ID),
        date=1,
        user_id=_USER_ID,
        about="",
        invite=raw.types.ChatInvitePublicJoinRequests(),
        qts=1,
    )

    chat = raw.types.Chat(
        id=_CHAT_ID,
        title="group",
        photo=raw.types.ChatPhotoEmpty(),
        participants_count=1,
        date=1,
        version=1,
    )

    request = await types.ChatJoinRequest._parse(
        client,
        update,
        users={},
        chats={_CHAT_ID: chat},
    )

    assert request.from_user == types.User(id=_USER_ID)
    assert await getattr(request, request_method_name)() is True
    assert calls == [{"chat_id": -_CHAT_ID, "user_id": _USER_ID}]


@_ANSWER_METHODS
@pytest.mark.asyncio
async def test_a_request_built_by_hand_is_answered_by_the_id_of_its_user(
    client: pyrogram.Client,
    client_method_name: str,
    request_method_name: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _record_calls(
        client=client,
        client_method_name=client_method_name,
        monkeypatch=monkeypatch,
    )

    request = types.ChatJoinRequest(
        client=client,
        chat=types.Chat(id=-_CHAT_ID),
        from_user=types.User(id=_USER_ID),
        date=datetime.fromtimestamp(1, tz=timezone.utc),
    )

    assert await getattr(request, request_method_name)() is True
    assert calls == [{"chat_id": -_CHAT_ID, "user_id": _USER_ID}]
