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


class SetNewsfeedMessageInterest:
    async def set_newsfeed_message_interest(
        self: pyrogram.Client,
        chat_id: int | str,
        message_id: int,
        is_interesting: bool,
    ) -> bool:
        """Tell Telegram whether a recommended post interests the user to improve future recommendations.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the channel.

            message_id (``int``):
                Identifier of the recommended post.

            is_interesting (``bool``):
                Pass True if the user finds the post interesting and False otherwise.

        Returns:
            ``bool``: True on success.
        """
        rpc = raw.functions.feed.LikePost if is_interesting else raw.functions.feed.DislikePost
        return await self.invoke(rpc(peer=await self.resolve_peer(chat_id), msg_id=message_id))
