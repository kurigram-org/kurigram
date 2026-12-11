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

from pyrogram import raw, utils

from ..object import Object

if TYPE_CHECKING:
    from datetime import datetime


class AuctionBid(Object):
    """Describes a bid in an auction.

    Parameters:
        star_count (``int``):
            The number of Telegram Stars that were put in the bid.

        bid_date (:py:obj:`~datetime.datetime`):
            Date when the bid was made.

        position (``int``):
            Position of the bid in the list of all bids.
    """

    def __init__(self, *, star_count: int, bid_date: datetime, position: int):
        super().__init__()

        self.star_count = star_count
        self.bid_date = bid_date
        self.position = position

    @staticmethod
    def _parse(auction_bid: raw.base.AuctionBidLevel) -> AuctionBid:
        return AuctionBid(
            star_count=auction_bid.amount,
            bid_date=utils.timestamp_to_datetime(auction_bid.date),
            position=auction_bid.pos,
        )
