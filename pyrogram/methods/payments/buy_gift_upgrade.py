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
from pyrogram import raw


class BuyGiftUpgrade:
    async def buy_gift_upgrade(
        self: pyrogram.Client, owner_id: int | str, prepaid_upgrade_hash: str, star_count: int
    ) -> bool:
        """Pays for upgrade of a regular gift that is owned by another user or channel chat.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            owner_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For a contact that exists in your Telegram address book you can use his phone number (str).

            prepaid_upgrade_hash (``str``):
                Prepaid upgrade hash as received along with the gift.

            star_count (``int``):
                The amount of Telegram Stars the user agreed to pay for the upgrade.
                Must be equal to gift.upgrade_price.

        Returns:
            ``bool``: On success, True is returned.
        """
        invoice = raw.types.InputInvoiceStarGiftPrepaidUpgrade(
            peer=await self.resolve_peer(owner_id), hash=prepaid_upgrade_hash
        )

        form = await self.invoke(raw.functions.payments.GetPaymentForm(invoice=invoice))

        if star_count < 0:
            raise ValueError("Invalid amount of Telegram Stars specified.")

        if form.invoice.prices[0].amount > star_count:
            raise ValueError("Have not enough Telegram Stars.")

        await self.invoke(
            raw.functions.payments.SendStarsForm(form_id=form.form_id, invoice=invoice)
        )

        return True
