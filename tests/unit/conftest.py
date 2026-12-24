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
"""An offline client whose requests a scripted Telegram answers, for parsing that fetches."""

from __future__ import annotations as _annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import pytest

from pyrogram import Client, raw, utils

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject


@dataclass
class TelegramDouble:
    """Answers a request from `answers` by its type, else with `answer`, recording it in `queries`."""

    answer: TLObject | Exception = field(
        default_factory=lambda: raw.types.messages.Messages(
            messages=[],
            chats=[],
            users=[],
            topics=[],
        )
    )

    answers: dict[type[TLObject], TLObject | Exception] = field(default_factory=dict)

    queries: list[TLObject] = field(default_factory=list)

    async def invoke(
        self,
        query: TLObject,
        *,
        sleep_threshold: float | None = None,
    ) -> TLObject:
        self.queries.append(query)

        answer = self.answers.get(type(query), self.answer)

        if isinstance(answer, Exception):
            raise answer

        return answer


async def _resolve_peer(peer_id: int | str) -> raw.base.InputPeer:
    raw_peer_id = utils.get_raw_peer_id(int(peer_id))

    if utils.get_peer_type(int(peer_id)) == "channel":
        return raw.types.InputPeerChannel(
            channel_id=raw_peer_id,
            access_hash=0,
        )

    return raw.types.InputPeerUser(
        user_id=raw_peer_id,
        access_hash=0,
    )


@pytest.fixture
def telegram() -> TelegramDouble:
    return TelegramDouble()


@pytest.fixture
def scripted_client(
    monkeypatch: pytest.MonkeyPatch,
    telegram: TelegramDouble,
) -> Client:
    client = Client(
        name="offline",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    monkeypatch.setattr(client, "invoke", telegram.invoke)
    monkeypatch.setattr(client, "resolve_peer", _resolve_peer)

    return client
