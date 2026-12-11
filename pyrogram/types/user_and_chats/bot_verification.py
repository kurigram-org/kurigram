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
from pyrogram import raw, types

from ..object import Object


class BotVerification(Object):
    """Information about bot verification.

    Parameters:
        bot (:obj:`~pyrogram.types.User`, *optional*):
            Bot that verified this user or chat.

        custom_emoji_id (``str``):
            Custom emoji icon identifier.

        description (:obj:`~pyrogram.types.FormattedText`, *optional*):
            Additional description about the verification.
    """

    def __init__(
        self,
        *,
        bot: types.User | None = None,
        custom_emoji_id: str,
        description: types.FormattedText | None = None,
    ) -> None:
        self.bot = bot
        self.custom_emoji_id = custom_emoji_id
        self.description = description

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        verification: raw.types.BotVerification | None,
        users: dict[int, raw.base.User],
    ) -> BotVerification | None:
        if not verification:
            return None

        return BotVerification(
            bot=await types.User._parse(client, users.get(verification.bot_id)),
            custom_emoji_id=str(verification.icon),
            description=await types.FormattedText._parse(client, verification.description),
        )
