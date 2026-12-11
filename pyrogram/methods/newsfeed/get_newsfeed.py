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

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


class GetNewsfeed:
    async def get_newsfeed(
        self: pyrogram.Client,
        chat_folder_id: int = 0,
        from_position: types.NewsfeedPosition | None = None,
        from_read_position: bool = False,
        offset: int = 0,
        limit: int = 0,
    ) -> AsyncGenerator[types.Message, None]:
        """Get channel posts from the newsfeed in reverse chronological order.

        The feed includes joined channels hidden from chat lists. Pass a chat folder to get posts
        from its channels only.

        Telegram controls availability and may require Telegram Premium.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_folder_id (``int``, *optional*):
                Chat folder identifier.
                If omitted, the feed includes all joined channels.

            from_position (:obj:`~pyrogram.types.NewsfeedPosition`, *optional*):
                Starting position.
                Omit to start from the newest post.

            from_read_position (``bool``, *optional*):
                Start from the last read position and ignore *from_position*.

            offset (``int``, *optional*):
                Starts at the specified position by default.
                Use -99 to -1 to include newer posts.

            limit (``int``, *optional*):
                Maximum number of posts to yield. By default, all available posts are returned.

        Returns:
            ``Generator``: A generator yielding :obj:`~pyrogram.types.Message` objects.

        Example:
            .. code-block:: python

                async for message in app.get_newsfeed(limit=100):
                    print(message.text)
        """
        current: int = 0
        total: int = limit or (1 << 31) - 1
        limit: int = min(100, max(total, -offset))
        offset_position: raw.types.FeedPosition | None = None

        while True:
            position = offset_position

            if position is None and from_position is not None and not from_read_position:
                position = await from_position.write(self)

            r = await self.invoke(
                raw.functions.feed.GetFeed(
                    filter_id=chat_folder_id,
                    offset_position=position,
                    offset_to_max_read=from_read_position,
                    add_offset=offset,
                    limit=limit,
                    hash=0,
                )
            )

            if isinstance(r, raw.types.feed.FeedMessagesNotModified) or not r.messages:
                return

            messages = await utils.parse_messages(self, r, replies=0)
            next_position = r.min_position

            for post, message in zip(r.messages, messages, strict=True):
                if isinstance(post, raw.types.MessageEmpty):
                    continue

                next_position = raw.types.FeedPosition(
                    date=post.date, peer=post.peer_id, id=post.id
                )
                if next_position == offset_position:
                    continue

                yield message

                current += 1
                if current >= total:
                    return

            if next_position is None or next_position == offset_position:
                return

            offset_position = next_position
            from_read_position = False
            offset = 0
            # Telegram may include the starting post again on the next page.
            limit = min(100, total - current + 1)
