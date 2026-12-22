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
from pyrogram import enums, raw


class AnswerChatJoinRequestQuery:
    async def answer_chat_join_request_query(
        self: pyrogram.Client,
        chat_join_request_query_id: str,
        result: enums.ChatJoinRequestQueryResult,
    ) -> bool:
        """Use this method to process a received chat join request query.

        .. include:: /_includes/usable-by/bots.rst

        Parameters:
            chat_join_request_query_id (``str``):
                Unique identifier of the join request query.

            result (:obj:`~pyrogram.enums.ChatJoinRequestQueryResult`):
                Result of the query.

        Returns:
            ``bool``: On success True is returned.
        """
        return await self.invoke(
            raw.functions.bots.SetJoinChatResults(
                query_id=int(chat_join_request_query_id), result=result.value()
            )
        )
