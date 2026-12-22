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


class MessageReactionUpdated(Object, Update):
    """This object represents a change of a reaction on a message performed by a user.
    A reaction to a message was changed by a user.
    The update isn't received for reactions set by bots.

    These updates are heavy and their changes may be delayed by a few minutes.

    Parameters:
        chat (:obj:`~pyrogram.types.Chat`, *optional*):
            The chat containing the message the user reacted to.

        message_id (``int``):
            Unique identifier of the message inside the chat.

        user (:obj:`~pyrogram.types.User`, *optional*):
            The user that changed the reaction, if the user isn't anonymous.

        actor_chat (:obj:`~pyrogram.types.Chat`, *optional*):
            The chat on behalf of which the reaction was changed, if the user is anonymous.

        date (:py:obj:`~datetime.datetime`):
            Date of change of the reaction.

        old_reaction (List of :obj:`~pyrogram.types.Reaction`):
            Previous list of reaction types that were set by the user.

        new_reaction (List of :obj:`~pyrogram.types.Reaction`):
            New list of reaction types that have been set by the user.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        chat: types.Chat | None,
        message_id: int,
        user: types.User | None,
        actor_chat: types.Chat | None,
        date: datetime,
        old_reaction: list[types.Reaction],
        new_reaction: list[types.Reaction],
    ):
        super().__init__(client)

        self.chat = chat
        self.message_id = message_id
        self.user = user
        self.actor_chat = actor_chat
        self.date = date
        self.old_reaction = old_reaction
        self.new_reaction = new_reaction

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        update: raw.types.UpdateBotMessageReaction,
        users: dict[int, raw.types.User],
        chats: dict[int, raw.types.Chat],
    ) -> MessageReactionUpdated:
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

        user = None
        actor_chat = None

        raw_actor_peer_id = utils.get_raw_peer_id(update.actor)
        actor_peer_id = utils.get_peer_id(update.actor)

        if actor_peer_id > 0:
            raw_user = users.get(raw_actor_peer_id)
            user = await types.User._parse(client, raw_user) if raw_user is not None else None
        else:
            actor_chat = await types.Chat._parse_channel_chat(client, chats[raw_actor_peer_id])

        return MessageReactionUpdated(
            client=client,
            chat=chat,
            message_id=update.msg_id,
            user=user,
            actor_chat=actor_chat,
            date=utils.timestamp_to_datetime(update.date),
            old_reaction=[
                types.Reaction._parse(client, reaction)
                if not isinstance(reaction, raw.types.ReactionEmpty)
                else None
                for reaction in update.old_reactions
            ],
            new_reaction=[
                types.Reaction._parse(client, reaction)
                if not isinstance(reaction, raw.types.ReactionEmpty)
                else None
                for reaction in update.new_reactions
            ],
        )
