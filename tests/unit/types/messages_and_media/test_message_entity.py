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

from typing import Final

import pytest

from pyrogram import enums, raw, types

# The supergroup a `min` user was seen in.
_SEEN_IN: Final[raw.types.InputPeerChannel] = raw.types.InputPeerChannel(
    channel_id=5,
    access_hash=55,
)


class _FakeClient:
    """Resolves every id to one fixed peer."""

    def __init__(self, peer: raw.base.InputPeer) -> None:
        self._peer = peer

    async def resolve_peer(self, peer_id: int) -> raw.base.InputPeer:
        return self._peer


@pytest.mark.parametrize(
    ("peer", "expected_user"),
    [
        pytest.param(
            raw.types.InputPeerUser(
                user_id=42,
                access_hash=7,
            ),
            raw.types.InputUser(
                user_id=42,
                access_hash=7,
            ),
            id="user",
        ),
        # A `min` user, which `resolve_peer` addresses through a message it was seen in.
        pytest.param(
            raw.types.InputPeerUserFromMessage(
                peer=_SEEN_IN,
                msg_id=3,
                user_id=42,
            ),
            raw.types.InputUserFromMessage(
                peer=_SEEN_IN,
                msg_id=3,
                user_id=42,
            ),
            id="min-user",
        ),
    ],
)
async def test_text_mention_writes_an_input_user(
    peer: raw.base.InputPeer,
    expected_user: raw.base.InputUser,
) -> None:
    entity = types.MessageEntity(
        client=_FakeClient(peer),
        type=enums.MessageEntityType.TEXT_MENTION,
        offset=0,
        length=3,
        user=types.User(id=42),
    )

    written = await entity.write()

    expected = raw.types.InputMessageEntityMentionName(
        offset=0,
        length=3,
        user_id=expected_user,
    )

    # `InputMessageEntityMentionName.user_id` is an `InputUser`. Compared as bytes, since
    #  `TLObject.__eq__` looks at the fields only and would let the `InputPeer` pass.
    assert written.write() == expected.write()
