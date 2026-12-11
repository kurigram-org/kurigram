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


class CreateBot:
    async def create_bot(
        self: pyrogram.Client,
        manager_bot_user_id: int | str,
        name: str,
        username: str,
        via_link: bool | None = None,
    ) -> types.User:
        """Creates a bot which will be managed by another bot.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            manager_bot_user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the bot that will manage the created bot.

            name (``str``):
                Name of the bot, 1-64 characters.

            username (``str``):
                Username of the bot.
                The username must end with "bot".
                Use :meth:`~pyrogram.Client.check_bot_username` to find whether the name is suitable.

            via_link (``bool``, *optional*):
                Pass True if the bot is created from link.

        Returns:
            :obj:`~pyrogram.types.User`: On success, created bot is returned.
        """
        r = await self.invoke(
            raw.functions.bots.CreateBot(
                name=name,
                username=username,
                manager_id=utils.get_input_user_or_channel(
                    await self.resolve_peer(manager_bot_user_id)
                ),
                via_deeplink=via_link,
            )
        )

        return utils.require_parsed(await types.User._parse(self, r))
