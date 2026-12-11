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


class ReadNewsfeed:
    async def read_newsfeed(
        self: pyrogram.Client,
        position: types.NewsfeedPosition,
        chat_folder_id: int = 0,
    ) -> bool:
        """Mark channel posts as read up to the given position.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            position (:obj:`~pyrogram.types.NewsfeedPosition`):
                Position of the last read post.

            chat_folder_id (``int``, *optional*):
                Chat folder identifier.
                If omitted, the feed includes all joined channels.

        Returns:
            ``bool``: True on success.
        """
        await self.invoke(
            raw.functions.feed.ReadFeed(
                filter_id=chat_folder_id, max_position=await position.write(self)
            )
        )

        return True
