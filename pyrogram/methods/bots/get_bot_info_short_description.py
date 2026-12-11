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


class GetBotInfoShortDescription:
    async def get_bot_info_short_description(
        self: pyrogram.Client,
        language_code: str = "",
        for_my_bot: int | str | None = None,
    ) -> str:
        """Use this method to get the current / owned bot short description for the given user language.

        .. note::

            If the current account is an User, can be called only if the ``for_my_bot`` has ``can_be_edited`` property set to True.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            language_code (``str``, *optional*):
                A two-letter ISO 639-1 language code or an empty string

            for_my_bot (``int`` | ``str``, *optional*):
                Unique identifier (int) or username (str) of the bot whose short description is returned, instead of the current user's.
                The bot should have ``can_be_edited`` property set to True.

        Returns:
            ``str``: On success, returns the text shown on a bot's profile page and sent together with the link when users share the bot in the given language.

        Example:
            .. code-block:: python

                bot_short_description = await app.get_bot_info_short_description()
        """

        bot_info = await self.invoke(
            raw.functions.bots.GetBotInfo(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(for_my_bot))
                if for_my_bot
                else None,
                lang_code=language_code,
            )
        )

        return bot_info.about
