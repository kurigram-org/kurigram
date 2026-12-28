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


from pyrogram import raw, utils

from ..object import Object
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


class TonWalletStakingInfo(Object):
    """Staking information for a TON wallet.

    Parameters:
        is_halted (``bool``):
            Whether staking operations are halted.

        are_deposits_closed (``bool``):
            Whether additional deposits are closed.

        annual_rate (``float``):
            Estimated annual rate as a fraction. For example, 0.114 means 11.4% per year.

        staked_amount (``int``):
            Amount currently staked, in the smallest units of TON Grams.

        available_amount (``int``):
            Staked amount that can be withdrawn immediately, in the smallest units of TON Grams.

        pending_amount (``int``):
            Amount of pending withdrawals, in the smallest units of TON Grams.

        round_close_date (:py:obj:`~datetime.datetime`, *optional*):
            When the current staking round closes.

        expected_daily_profit_amount (``int``, *optional*):
            Expected profit from the current staking position in a day at the current rate, in the smallest units of TON Grams.

        expected_monthly_profit_amount (``int``, *optional*):
            Expected profit from the current staking position in 30 days at the current rate, in the smallest units of TON Grams.

        total_profit_amount (``int``, *optional*):
            Total profit received from staking for all time, including the current position and the pending amount, in the smallest units of TON Grams
    """

    def __init__(
        self,
        *,
        is_halted: bool,
        are_deposits_closed: bool,
        annual_rate: float,
        staked_amount: int,
        available_amount: int,
        pending_amount: int,
        round_close_date: datetime | None = None,
        expected_daily_profit_amount: int | None = None,
        expected_monthly_profit_amount: int | None = None,
        total_profit_amount: int | None = None,
    ) -> None:
        super().__init__()
        self.is_halted = is_halted
        self.are_deposits_closed = are_deposits_closed
        self.annual_rate = annual_rate
        self.staked_amount = staked_amount
        self.available_amount = available_amount
        self.pending_amount = pending_amount
        self.round_close_date = round_close_date
        self.expected_daily_profit_amount = expected_daily_profit_amount
        self.expected_monthly_profit_amount = expected_monthly_profit_amount
        self.total_profit_amount = total_profit_amount

    @staticmethod
    def _parse(info: raw.types.wallet.StakingInfo) -> TonWalletStakingInfo:
        return TonWalletStakingInfo(
            is_halted=bool(info.halted),
            are_deposits_closed=bool(info.deposits_closed),
            annual_rate=info.apr,
            staked_amount=info.staked,
            available_amount=info.available,
            pending_amount=info.pending_ton,
            round_close_date=utils.timestamp_to_datetime(info.round_closes_at),
            expected_daily_profit_amount=info.daily_profit,
            expected_monthly_profit_amount=info.monthly_profit,
            total_profit_amount=info.earned_total,
        )


class TonWalletStakingTransaction(Object):
    """A prepared TON staking or unstaking transaction.

    Parameters:
        destination_address (``str``):
            Destination wallet address.

        gram_amount (``int``):
            Amount to attach to the transaction in the smallest units of TON Grams.

        body (``bytes``):
            Transaction payload.
    """

    def __init__(self, *, destination_address: str, gram_amount: int, body: bytes) -> None:
        super().__init__()
        self.destination_address = destination_address
        self.gram_amount = gram_amount
        self.body = body

    @staticmethod
    def _parse(transaction: raw.types.wallet.StakingPrepared) -> TonWalletStakingTransaction:
        return TonWalletStakingTransaction(
            destination_address=transaction.destination,
            gram_amount=transaction.value,
            body=transaction.body,
        )
