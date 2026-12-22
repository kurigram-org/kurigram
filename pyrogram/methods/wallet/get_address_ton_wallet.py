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


class GetAddressTonWallet:
    async def get_address_ton_wallet(
        self: pyrogram.Client,
        address: str,
    ) -> types.UserTonWalletAddress:
        """Returns information about a TON wallet with the given address.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            address (``str``):
                Address in the TON blockchain.

        Returns:
            :obj:`~pyrogram.types.UserTonWalletAddress`: The information about the TON wallet.
        """
        r = await self.invoke(raw.functions.wallet.GetUserAddresses(id=[], addresses=[address]))

        return await types.UserTonWalletAddress._parse(self, r.address, utils.users_by_id(r.users))
