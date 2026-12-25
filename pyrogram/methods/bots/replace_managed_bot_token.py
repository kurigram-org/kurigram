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


class ReplaceManagedBotToken:
    async def replace_managed_bot_token(
        self: pyrogram.Client,
        user_id: int | str,
    ) -> str:
        """Use this method to revoke the current token of a managed bot and generate a new one.

        .. include:: /_includes/usable-by/bots.rst

        Parameters:
            user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the managed bot whose token will be replaced.

        Returns:
            ``str``: On success, new bot token is returned.
        """
        r = await self.invoke(
            raw.functions.bots.ExportBotToken(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(user_id)),
                revoke=True,
            )
        )

        return r.token
