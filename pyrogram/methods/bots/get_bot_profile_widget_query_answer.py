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


class GetBotProfileWidgetQueryAnswer:
    async def get_bot_profile_widget_query_answer(
        self: pyrogram.Client,
        bot_user_id: int | str,
        query_type: types.WidgetQueryType,
        data: bytes,
    ) -> str:
        """Send a profile widget query to a bot and return its answer.

        Telegram returns an RPC error if the bot fails to answer before the query times out.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            bot_user_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the bot.

            query_type (:obj:`~pyrogram.types.WidgetQueryType`):
                The type and parameters of the widget query.

            data (``bytes``):
                Data sent with the query.

        Returns:
            ``str``: The answer data, or an empty string if no data was returned.
        """
        r = await self.invoke(
            raw.functions.bots.GetProfileWidgetQueryAnswer(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(bot_user_id)),
                query_type=query_type.write(),
                data=data,
            )
        )
        return r.result or ""
