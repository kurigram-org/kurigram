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

from pyrogram import raw, types, utils
from ..object import Object

if TYPE_CHECKING:
    from datetime import datetime


class CheckedGiftCode(Object):
    """Contains checked gift code data.

    Parameters:
        date (:py:obj:`~datetime.datetime`):
            Date when the giveaway was launched.

        month_count (``int``):
            Number of months the Telegram Premium subscription will be active after code activation.

        day_count (``int``):
            Number of days the Telegram Premium subscription will be active after code activation.

        via_giveaway (``bool``, *optional*):
            True if the gift code is received via giveaway.

        from_chat (:obj:`~pyrogram.types.Chat`, *optional*):
            The channel where the gift code was won.

        winner (:obj:`~pyrogram.types.User`, *optional*):
            The user who won the giveaway.

        giveaway_message_id (``int``, *optional*):
            Identifier of the message from chat where the giveaway was launched.

        used_date (:py:obj:`~datetime.datetime`, *optional*):
            Date when the gift code was used.
    """

    def __init__(
        self,
        *,
        date: datetime,
        month_count: int,
        day_count: int,
        via_giveaway: bool | None = None,
        from_chat: types.Chat | None = None,
        winner: types.User | None = None,
        giveaway_message_id: int | None = None,
        used_date: datetime | None = None,
    ):
        super().__init__()

        self.date = date
        self.month_count = month_count
        self.day_count = day_count
        self.via_giveaway = via_giveaway
        self.from_chat = from_chat
        self.winner = winner
        self.giveaway_message_id = giveaway_message_id
        self.used_date = used_date

    @staticmethod
    async def _parse(client, checked_gift_code: raw.types.payments.CheckedGiftCode, users, chats):
        from_chat = None
        winner = None

        raw_from_chat = chats.get(utils.get_raw_peer_id(checked_gift_code.from_id))
        if raw_from_chat is not None:
            from_chat = await types.Chat._parse_chat(client, raw_from_chat)

        raw_winner = users.get(checked_gift_code.to_id)
        if raw_winner is not None:
            winner = await types.User._parse(client, raw_winner)

        return CheckedGiftCode(
            date=utils.timestamp_to_datetime(checked_gift_code.date),
            month_count=utils.get_premium_duration_month_count(checked_gift_code.days),
            day_count=checked_gift_code.days,
            via_giveaway=getattr(checked_gift_code, "via_giveaway", None),
            from_chat=from_chat,
            winner=winner,
            giveaway_message_id=getattr(checked_gift_code, "giveaway_msg_id", None),
            used_date=utils.timestamp_to_datetime(checked_gift_code.used_date)
            if checked_gift_code.used_date
            else None,
        )
