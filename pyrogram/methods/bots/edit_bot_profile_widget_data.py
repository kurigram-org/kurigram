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


class EditBotProfileWidgetData:
    async def edit_bot_profile_widget_data(
        self: pyrogram.Client,
        public_data: str,
        cache_time: int | None = None,
    ) -> bool:
        """Edit the public data of the bot's profile widget.

        .. include:: /_includes/usable-by/bots.rst

        Parameters:
            public_data (``str``):
                New public data.

            cache_time (``int``, *optional*):
                Cache duration in seconds, from 5 to 3600.
                Omit to keep the current duration, which defaults to 30 seconds.

        Returns:
            ``bool``: True on success.
        """
        return await self.invoke(
            raw.functions.bots.EditProfileWidgetData(public_data=public_data, cache_time=cache_time)
        )
