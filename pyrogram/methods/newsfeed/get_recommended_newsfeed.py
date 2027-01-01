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
from pyrogram import raw, types, utils


class GetRecommendedNewsfeed:
    async def get_recommended_newsfeed(
        self: pyrogram.Client,
        limit: int = 100,
        refresh: bool = False,
    ) -> types.NewsfeedRecommendations:
        """Get recommended channel posts for the newsfeed.

        Telegram controls availability and may require Telegram Premium.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            limit (``int``, *optional*):
                Maximum number of posts to fetch, between 1 and 200.

            refresh (``bool``, *optional*):
                Pass True when the user explicitly requests a refresh.

        Returns:
            :obj:`~pyrogram.types.NewsfeedRecommendations`: The recommended posts.
        """
        r = await self.invoke(raw.functions.feed.GetForYou(limit=limit, refresh=refresh))

        users = utils.users_by_id(r.users)
        chats = utils.chats_by_id(r.chats)

        return await types.NewsfeedRecommendations._parse(self, r, users, chats)
