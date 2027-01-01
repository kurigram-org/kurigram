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
from pyrogram import raw, enums, utils


class GetWebAppUrl:
    async def get_web_app_url(
        self: pyrogram.Client,
        bot_user_id: int | str,
        url: str | None = None,
        platform: enums.ClientPlatform | None = None,
    ) -> str:
        """Returns an HTTPS URL of a Web App to open from the side menu,
        a :obj:`~pyrogram.types.KeyboardButton` button with web app type,
        or an :obj:`~pyrogram.types.InlineKeyboardButton` button with web app type.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            bot_user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target bot.

            url (``str``, *optional*):
                The URL from :obj:`~pyrogram.types.KeyboardButton` button with web app type,
                or an :obj:`~pyrogram.types.InlineKeyboardButton` button with web app type,
                or an None when the bot is opened from the side menu.

            platform (:obj:`~pyrogram.enums.ClientPlatform`, *optional*):
                The platform on which the link will be opened.

        Returns:
            ``str``: On success, returns the url of a Web App.

        Example:
            .. code-block:: python

                link = await client.get_web_app_url(bot_user_id)
        """
        if platform is None:
            platform = self.client_platform

        r = await self.invoke(
            raw.functions.messages.RequestSimpleWebView(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(bot_user_id)),
                platform=platform.value,
                from_side_menu=True if url is None else None,
                url=url,
            )
        )

        return r.url
