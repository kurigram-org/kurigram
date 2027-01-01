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

import logging

import pyrogram
from pyrogram import raw, types

from .input_message_content import InputMessageContent

log = logging.getLogger(__name__)


class InputRichMessageContent(InputMessageContent):
    """Content of a rich message to be sent as the result of an inline query.

    Parameters:
        rich_message (:obj:`pyrogram.types.InputRichMessage` | :obj:`pyrogram.types.RichMessage`):
            The message to be sent.
    """

    def __init__(
        self,
        rich_message: types.InputRichMessage | types.RichMessage,
    ):
        super().__init__()

        self.rich_message = rich_message

    async def write(self, client: pyrogram.Client, reply_markup):
        return raw.types.InputBotInlineMessageRichMessage(
            rich_message=await self.rich_message.write(client=client),
            reply_markup=await reply_markup.write(client) if reply_markup else None,
        )
