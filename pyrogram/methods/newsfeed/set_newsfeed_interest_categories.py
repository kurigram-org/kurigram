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


class SetNewsfeedInterestCategories:
    async def set_newsfeed_interest_categories(
        self: pyrogram.Client,
        category_ids: list[int],
    ) -> bool:
        """Replace the current user's interest categories for newsfeed recommendations.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            category_ids (List of ``int``):
                Identifiers of the categories to select.

        Returns:
            ``bool``: True on success.
        """
        return await self.invoke(
            raw.functions.feed.SetInterestCategories(category_ids=category_ids)
        )
