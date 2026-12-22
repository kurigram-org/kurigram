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


class GetTonWalletStakeTransaction:
    async def get_ton_wallet_stake_transaction(
        self: pyrogram.Client,
        amount: int = 0,
        stake_all: bool = False,
    ) -> types.TonWalletStakingTransaction:
        """Prepare a TON wallet transaction to stake Grams.

        The amount staked is 1,000,000,000 smallest units less than the amount attached to
        the transaction.
        The remainder is returned to the wallet.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            amount (``int``, *optional*):
                Amount to stake, in the smallest units of TON Grams.
                It must exceed 1,000,000,000 unless *stake_all* is True, in which case this parameter is ignored.

            stake_all (``bool``, *optional*):
                Stake the available balance, reserving funds for a future withdrawal.

        Returns:
            :obj:`~pyrogram.types.TonWalletStakingTransaction`: The prepared transaction.
        """
        r = await self.invoke(
            raw.functions.wallet.Stake(amount=0 if stake_all else amount, stake_all=stake_all)
        )
        return types.TonWalletStakingTransaction._parse(r)
