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
from pyrogram import raw, utils
from pyrogram import types


class GetBoosts:
    async def get_boosts(
        self: pyrogram.Client,
    ) -> list[types.MyBoost]:
        """Get your boosts list

        .. include:: /_includes/usable-by/users.rst

        Returns:
            List of :obj:`~pyrogram.types.MyBoost`: On success.

        Example:
            .. code-block:: python

                # get boosts list
                await app.get_boosts()
        """
        r = await self.invoke(raw.functions.premium.GetMyBoosts())

        users = utils.users_by_id(r.users)
        chats = utils.chats_by_id(r.chats)

        return types.List(
            [
                await types.MyBoost._parse(
                    self,
                    boost,
                    users,
                    chats,
                )
                for boost in r.my_boosts
            ]
        )
