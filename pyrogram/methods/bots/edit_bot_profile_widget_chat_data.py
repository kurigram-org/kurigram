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
from pyrogram import raw, utils


class EditBotProfileWidgetChatData:
    async def edit_bot_profile_widget_chat_data(
        self: pyrogram.Client,
        user_id: int | str,
        chat_data: str,
    ) -> bool:
        """Edit the bot's profile widget data for a particular user.

        .. include:: /_includes/usable-by/bots.rst

        Parameters:
            user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the user.

            chat_data (``str``):
                New user-specific data.

        Returns:
            ``bool``: True on success.
        """
        return await self.invoke(
            raw.functions.bots.EditProfileWidgetChatData(
                user_id=utils.get_input_user_or_channel(await self.resolve_peer(user_id)),
                chat_data=chat_data,
            )
        )
