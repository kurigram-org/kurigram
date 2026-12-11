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


class CommunityChatJoined(Object):
    """Describes a service message about a chat being joined by a user from a community.

    Parameters:
        community (:obj:`~pyrogram.types.Community`):
            The community from which the chat was joined.
    """

    def __init__(self, *, community: types.Community):
        super().__init__()

        self.community = community

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        action: raw.types.MessageActionChatJoinedViaCommunity,
        chats: dict[int, raw.base.Chat],
    ) -> CommunityChatJoined:
        raw_community = chats.get(action.community_id)

        return CommunityChatJoined(
            community=await types.Community._parse(client, raw_community)
            if isinstance(raw_community, (raw.types.Community, raw.types.CommunityForbidden))
            else None,
        )
