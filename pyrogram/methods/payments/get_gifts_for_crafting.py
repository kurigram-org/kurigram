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

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


class GetGiftsForCrafting:
    async def get_gifts_for_crafting(
        self: pyrogram.Client, regular_gift_id: int, limit: int = 0
    ) -> AsyncGenerator[types.Gift, None]:
        """Returns upgraded gifts of the current user that can be used to craft another gifts.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            regular_gift_id (``int``):
                Identifier of the regular gift that will be used for crafting.

            limit (``int``, *optional*):
                The maximum number of gifts to be returned.
                Must be positive and can't be greater than 100.

        Returns:
            ``Generator``: A generator yielding :obj:`~pyrogram.types.Gift` objects.
        """
        current = 0
        total = abs(limit) or (1 << 31) - 1
        limit = min(100, total)

        offset = ""

        while True:
            r = await self.invoke(
                raw.functions.payments.GetCraftStarGifts(
                    gift_id=regular_gift_id, offset=offset, limit=limit
                ),
                sleep_threshold=60,
            )

            users = utils.users_by_id(r.users)
            chats = utils.chats_by_id(r.chats)

            receiver = users.get(self.me.id) if self.me else None

            user_star_gifts = [
                await types.Gift._parse(self, gift, receiver, users=users, chats=chats)
                for gift in r.gifts
            ]

            if not user_star_gifts:
                return

            for gift in user_star_gifts:
                yield gift

                current += 1

                if current >= total:
                    return

            offset = r.next_offset

            if not offset:
                return
