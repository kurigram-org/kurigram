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

from typing import TYPE_CHECKING

from pyrogram import Client, enums, raw, types, utils

if TYPE_CHECKING:
    import pytest


async def test_parse_text_entities_resolves_a_text_mention_through_the_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = Client(
        name="parse_text_entities_mention",
        in_memory=True,
    )

    async def resolve_peer(peer_id: int) -> raw.types.InputPeerUser:
        return raw.types.InputPeerUser(
            user_id=peer_id,
            access_hash=456,
        )

    monkeypatch.setattr(client, "resolve_peer", resolve_peer)

    # Built with no client, as a caller builds one by hand.
    mention = types.MessageEntity(
        type=enums.MessageEntityType.TEXT_MENTION,
        offset=0,
        length=1,
        user=types.User(id=123),
    )

    parsed = await utils.parse_text_entities(
        client,
        "x",
        None,
        [mention],
    )

    assert parsed["message"] == "x"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            raw.types.InputMessageEntityMentionName(
                offset=0,
                length=1,
                user_id=raw.types.InputPeerUser(
                    user_id=123,
                    access_hash=456,
                ),
            )
        ),
    ]
