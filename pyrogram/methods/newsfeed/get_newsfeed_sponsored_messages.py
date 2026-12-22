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


class GetNewsfeedSponsoredMessages:
    async def get_newsfeed_sponsored_messages(
        self: pyrogram.Client,
        for_recommendations: bool = False,
    ) -> types.NewsfeedSponsoredMessages:
        """Get sponsored messages and their placement in the newsfeed.

        Fetch more after displaying the whole batch. If Telegram returns an empty batch, wait until
        the user reopens the newsfeed before fetching again. If the user reaches the end of the feed
        before seeing any sponsored message, display the first one after the final post.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            for_recommendations (``bool``, *optional*):
                Pass True for the recommendations feed and False for the regular channel feed.

        Returns:
            :obj:`~pyrogram.types.NewsfeedSponsoredMessages`: The ads and their placement.
        """
        r = await self.invoke(raw.functions.feed.GetSponsoredMessages(for_you=for_recommendations))

        users = (
            utils.users_by_id(r.users)
            if isinstance(r, raw.types.messages.SponsoredMessages)
            else {}
        )

        return await types.NewsfeedSponsoredMessages._parse(self, r, users)
