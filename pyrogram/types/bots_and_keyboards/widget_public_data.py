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

from pyrogram import raw

from ..object import Object


class WidgetPublicData(Object):
    """Public widget data and polling information.

    Parameters:
        data (``str``, *optional*):
            Widget data, if returned by Telegram.

        poll_period (``int``):
            Polling interval in seconds.
    """

    def __init__(self, *, data: str | None, poll_period: int) -> None:
        super().__init__()
        self.data = data
        self.poll_period = poll_period

    @staticmethod
    def _parse(result: raw.base.messages.WidgetPublicData) -> WidgetPublicData:
        if isinstance(result, raw.types.messages.WidgetPublicDataNotModified):
            return WidgetPublicData(data=None, poll_period=result.period)

        return WidgetPublicData(data=result.data, poll_period=result.period)
