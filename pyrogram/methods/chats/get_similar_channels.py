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


class GetSimilarChannels:
    async def get_similar_channels(
        self: pyrogram.Client, chat_id: int | str
    ) -> list[types.Chat] | None:
        """Get similar channels.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.

        Returns:
            List of :obj:`~pyrogram.types.Chat` | ``None``: On success, the list of channels is returned,
            otherwise, in case there is no similar channel, None is returned.

        Example:
            .. code-block:: python

                channels = await app.get_similar_channels(chat_id)
                print(channels)
        """
        chat = await self.resolve_peer(chat_id)

        if isinstance(chat, utils.PEERS_WITH_A_CHANNEL_ID):
            r = await self.invoke(
                raw.functions.channels.GetChannelRecommendations(
                    channel=utils.get_input_user_or_channel(chat)
                )
            )

            return (
                types.List([await types.Chat._parse_channel_chat(self, chat) for chat in r.chats])
                or None
            )
        else:
            raise ValueError(f'The chat_id "{chat_id}" belongs to a user or chat')
