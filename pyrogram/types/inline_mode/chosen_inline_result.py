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

from typing import TYPE_CHECKING

import pyrogram
from pyrogram import raw, types, utils

from ..object import Object
from ..update import Update

if TYPE_CHECKING:
    from re import Match


class ChosenInlineResult(Object, Update):
    """A :doc:`result <InlineQueryResult>` of an inline query chosen by the user and sent to their chat partner.

    .. note::

        In order to receive these updates, your bot must have "inline feedback" enabled. You can enable this feature
        with `@BotFather <https://t.me/botfather>`_.

    Parameters:
        result_id (``str``):
            The unique identifier for the result that was chosen.

        from_user (:obj:`~pyrogram.types.User`, *optional*):
            The user that chose the result.

        query (``str``):
            The query that was used to obtain the result.

        location (:obj:`~pyrogram.types.Location`, *optional*):
            Sender location, only for bots that require user location.

        inline_message_id (``str``, *optional*):
            Identifier of the sent inline message.
            Available only if there is an :doc:`inline keyboard <InlineKeyboardMarkup>` attached to the message.
            Will be also received in :doc:`callback queries <CallbackQuery>` and can be used to edit the message.

        matches (List of regex Matches, *optional*):
            A list containing all `Match Objects <https://docs.python.org/3/library/re.html#match-objects>`_ that match
            the query of this chosen query. Only applicable when using :obj:`filters.regex <pyrogram.filters.regex>`.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        result_id: str,
        from_user: types.User | None,
        query: str,
        location: types.Location | None = None,
        inline_message_id: str | None = None,
        matches: list[Match] | None = None,
    ):
        super().__init__(client)

        self.result_id = result_id
        self.from_user = from_user
        self.query = query
        self.location = location
        self.inline_message_id = inline_message_id
        self.matches = matches

    @staticmethod
    async def _parse(
        client, chosen_inline_result: raw.types.UpdateBotInlineSend, users
    ) -> ChosenInlineResult:
        raw_from_user = users.get(chosen_inline_result.user_id)

        return ChosenInlineResult(
            result_id=str(chosen_inline_result.id),
            from_user=await types.User._parse(client, raw_from_user)
            if raw_from_user is not None
            else None,
            query=chosen_inline_result.query,
            location=types.Location._parse(chosen_inline_result.geo)
            if isinstance(chosen_inline_result.geo, raw.types.GeoPoint)
            else None,
            inline_message_id=utils.pack_inline_message_id(chosen_inline_result.msg_id)
            if getattr(chosen_inline_result, "msg_id", None)
            else None,
        )
