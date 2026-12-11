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


class GetBotProfileWidgetPublicData:
    async def get_bot_profile_widget_public_data(
        self: pyrogram.Client,
        bot_user_id: int | str,
    ) -> types.WidgetPublicData:
        """Fetch public data for a bot's profile widget.

        Call this method when the widget is visible and has requested polling.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            bot_user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the bot.

        Returns:
            :obj:`~pyrogram.types.WidgetPublicData`: The data and the polling interval.
        """
        r = await self.invoke(
            raw.functions.bots.GetProfileWidgetPublicData(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(bot_user_id)),
                hash=0,
            )
        )
        return types.WidgetPublicData._parse(r)
