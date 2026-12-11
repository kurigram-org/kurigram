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

import pyrogram
from pyrogram import raw, types

from ..object import Object


class MessageReactions(Object):
    """Contains information about a message reactions.

    Parameters:
        reactions (List of :obj:`~pyrogram.types.Reaction`):
            Reactions list.

        are_tags (``bool``, *optional*):
            True, if the reactions are tags and Telegram Premium users can filter messages by them.

        paid_reactors (List of :obj:`~pyrogram.types.PaidReactor`, *optional*):
            Information about top users that added the paid reaction.

        can_get_added_reactions (``bool``, *optional*):
            True, if the list of added reactions is available.
    """

    # TODO: Add get_message_added_reactions method

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        reactions: list[types.Reaction],
        are_tags: bool | None = None,
        paid_reactors: list[types.PaidReactor] | None = None,
        can_get_added_reactions: bool | None = None,
    ):
        super().__init__(client)

        self.reactions = reactions
        self.are_tags = are_tags
        self.paid_reactors = paid_reactors
        self.can_get_added_reactions = can_get_added_reactions

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        message_reactions: raw.base.MessageReactions | None,
        users: dict[int, types.User],
        chats: dict[int, types.Chat],
    ) -> MessageReactions | None:
        if not message_reactions:
            return None

        return MessageReactions(
            client=client,
            reactions=types.List(
                [
                    types.Reaction._parse_count(client, reaction)
                    for reaction in message_reactions.results
                ]
            ),
            are_tags=message_reactions.reactions_as_tags,
            paid_reactors=types.List(
                [
                    await types.PaidReactor._parse(client, paid_reactor, users, chats)
                    for paid_reactor in message_reactions.top_reactors
                ]
            )
            if message_reactions.top_reactors
            else None,
            can_get_added_reactions=message_reactions.can_see_list,
        )
