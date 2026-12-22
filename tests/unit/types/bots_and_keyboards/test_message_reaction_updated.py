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

import pyrogram
from pyrogram import raw, types

_GROUP_ID: Final[int] = 7
_ACTOR_ID: Final[int] = 9


@pytest.mark.parametrize(
    ("old_reactions", "new_reactions", "expected"),
    [
        pytest.param(
            [raw.types.ReactionEmpty()],
            [raw.types.ReactionEmoji(emoticon="👍")],
            ([None], ["👍"]),
            id="old-empty",
        ),
        pytest.param(
            [raw.types.ReactionEmoji(emoticon="👍")],
            [raw.types.ReactionEmpty()],
            (["👍"], [None]),
            id="new-empty",
        ),
    ],
)
async def test_an_empty_reaction_parses_to_none_beside_a_full_one(
    old_reactions: list[raw.base.Reaction],
    new_reactions: list[raw.base.Reaction],
    *,
    expected: tuple[list[str | None], list[str | None]],
) -> None:
    # `Reaction._parse` raises `EmptyObjectError` for `reactionEmpty`, which Telegram sends
    #  for a reaction that was removed or not set yet.
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    update = raw.types.UpdateBotMessageReaction(
        peer=raw.types.PeerChat(chat_id=_GROUP_ID),
        msg_id=1,
        date=1,
        actor=raw.types.PeerUser(user_id=_ACTOR_ID),
        old_reactions=old_reactions,
        new_reactions=new_reactions,
        qts=1,
    )

    parsed = await types.MessageReactionUpdated._parse(
        client,
        update,
        users={},
        chats={
            _GROUP_ID: raw.types.Chat(
                id=_GROUP_ID,
                title="Group",
                photo=raw.types.ChatPhotoEmpty(),
                participants_count=2,
                date=1,
                version=1,
            ),
        },
    )

    assert (
        [reaction.emoji if reaction else None for reaction in parsed.old_reaction],
        [reaction.emoji if reaction else None for reaction in parsed.new_reaction],
    ) == expected
