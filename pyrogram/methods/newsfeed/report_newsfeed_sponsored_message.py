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


class ReportNewsfeedSponsoredMessage:
    async def report_newsfeed_sponsored_message(
        self: pyrogram.Client,
        message_id: bytes,
        option_id: bytes | None = None,
    ) -> types.SponsoredMessageReportResult:
        """Report a sponsored newsfeed message to Telegram moderators.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            message_id (``bytes``):
                Unique identifier of the sponsored message, from its *id* field.

            option_id (``bytes``, *optional*):
                Unique identifier of the selected report option.
                Omit for the initial request.

        Returns:
            :obj:`~pyrogram.types.SponsoredMessageReportResult`: The result or the next choice of options.
        """
        r = await self.invoke(
            raw.functions.messages.ReportSponsoredMessage(
                random_id=message_id,
                option=option_id or b"",
            )
        )
        return types.SponsoredMessageReportResult._parse(r)
