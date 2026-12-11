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


class GetTonWalletUnstakeTransaction:
    async def get_ton_wallet_unstake_transaction(
        self: pyrogram.Client,
        amount: int = 0,
        withdraw_all: bool = False,
    ) -> types.TonWalletStakingTransaction:
        """Prepare a TON wallet transaction to unstake Grams.

        The wallet receives the Grams immediately or after the current staking round ends.
        Pending withdrawals are shown in :obj:`~pyrogram.types.TonWalletStakingInfo`.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            amount (``int``, *optional*):
                Amount to withdraw, in the smallest units of TON Grams.
                Specify a positive amount unless *withdraw_all* is True, in which case this parameter is ignored.

            withdraw_all (``bool``, *optional*):
                Withdraw the entire staked balance.

        Returns:
            :obj:`~pyrogram.types.TonWalletStakingTransaction`: The prepared transaction.
        """
        r = await self.invoke(
            raw.functions.wallet.Unstake(
                amount=0 if withdraw_all else amount, withdraw_all=withdraw_all
            )
        )
        return types.TonWalletStakingTransaction._parse(r)
