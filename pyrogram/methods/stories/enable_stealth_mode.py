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


class EnableStealthMode:
    async def enable_stealth_mode(
        self: pyrogram.Client, past: bool | None = None, future: bool | None = None
    ) -> types.StoriesStealthMode:
        """Activates stories stealth mode.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            past (``bool``, *optional*):
                Pass True to erase views from any stories opened in the past stories_stealth_past_period seconds, as specified by the client configuration.

            future (``bool``, *optional*):
                Pass True to hide future story views for the next stories_stealth_future_period seconds, as specified by the client configuration.

        Returns:
            :obj:`~pyrogram.types.StoriesStealthMode`: On success, the information about stealth mode session is returned.

        Example:
            .. code-block:: python

                # Erase views from any stories opened in the past stories_stealth_past_period seconds
                await app.enable_stealth_mode(past=True)

                # Hide future story views for the next stories_stealth_future_period seconds
                await app.enable_stealth_mode(future=True)

                # Erase and hide story views in the past stories_stealth_past_period and the next stories_stealth_future_period seconds
                await app.enable_stealth_mode(past=True, future=True)
        """

        r = await self.invoke(raw.functions.stories.ActivateStealthMode(past=past, future=future))

        for i in r.updates:
            if isinstance(i, raw.types.UpdateStoriesStealthMode):
                return types.StoriesStealthMode._parse(i.stealth_mode)

        raise ValueError("The response contains no stealth mode update")
