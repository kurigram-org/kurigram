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

import pyrogram
from pyrogram import raw, types, utils

from ..object import Object
from ..update import Update

if TYPE_CHECKING:
    from datetime import datetime


class MessageReactionCountUpdated(Object, Update):
    """Reactions to a message with anonymous reactions were changed.

    These updates are heavy and their changes may be delayed by a few minutes.

    Parameters:
        chat (:obj:`~pyrogram.types.Chat`, *optional*):
            The chat containing the message the user reacted to.

        message_id (``int``):
            Unique identifier of the message inside the chat.

        date (:py:obj:`~datetime.datetime`):
            Date of change of the reaction.

        reactions (List of :obj:`~pyrogram.types.Reaction`):
            List of reactions that are present on the message.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        chat: types.Chat | None,
        message_id: int,
        date: datetime,
        reactions: list[types.Reaction],
    ):
        super().__init__(client)

        self.chat = chat
        self.message_id = message_id
        self.date = date
        self.reactions = reactions

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        update: raw.types.UpdateBotMessageReactions,
        users: dict[int, raw.types.User],
        chats: dict[int, raw.types.Chat],
    ) -> MessageReactionCountUpdated:
        peer_id = utils.get_peer_id(update.peer)
        raw_peer_id = utils.get_raw_peer_id(update.peer)

        if peer_id > 0:
            raw_user_chat = users.get(raw_peer_id)
            chat = (
                await types.Chat._parse_user_chat(client, raw_user_chat)
                if raw_user_chat is not None
                else None
            )
        else:
            chat = await types.Chat._parse_chat(client, chats[raw_peer_id])

        return MessageReactionCountUpdated(
            client=client,
            chat=chat,
            message_id=update.msg_id,
            date=utils.timestamp_to_datetime(update.date),
            reactions=[
                types.Reaction._parse_count(client, reaction) for reaction in update.reactions
            ],
        )
