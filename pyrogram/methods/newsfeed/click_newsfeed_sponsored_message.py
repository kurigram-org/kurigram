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
from pyrogram import raw


class ClickNewsfeedSponsoredMessage:
    async def click_newsfeed_sponsored_message(
        self: pyrogram.Client,
        message_id: bytes,
        is_media_click: bool = False,
        from_fullscreen: bool = False,
    ) -> bool:
        """Record that the user opened the advertised chat through a sponsored newsfeed message.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            message_id (``bytes``):
                Unique identifier of the sponsored message, from its *id* field.

            is_media_click (``bool``, *optional*):
                Whether the click was on the media.

            from_fullscreen (``bool``, *optional*):
                Whether the video was expanded to full screen before the click.

        Returns:
            ``bool``: True on success.
        """
        return await self.invoke(
            raw.functions.messages.ClickSponsoredMessage(
                random_id=message_id,
                media=is_media_click,
                fullscreen=from_fullscreen,
            )
        )
