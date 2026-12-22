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

from ..object import Object


class PollOptionAdded(Object):
    """Describes a service message about an option added to a poll.

    Parameters:
        poll_message (:obj:`~pyrogram.types.Message`, *optional*):
            Message containing the poll to which the option was added, if known.

        option_persistent_id (``str``):
            Unique identifier of the added option.

        text (:obj:`~pyrogram.types.FormattedText`, *optional*):
            Option text.
    """

    def __init__(
        self,
        *,
        poll_message: types.Message | None = None,
        option_persistent_id: str,
        text: types.FormattedText,
    ):
        super().__init__()

        self.poll_message = poll_message
        self.option_persistent_id = option_persistent_id
        self.text = text

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        reply_message: types.Message | None,
        poll_option_added: raw.types.MessageActionPollAppendAnswer,
    ) -> PollOptionAdded:
        if not isinstance(poll_option_added, raw.types.MessageActionPollAppendAnswer):
            return

        answer = poll_option_added.answer

        return PollOptionAdded(
            poll_message=reply_message,
            option_persistent_id=answer.option.decode(),
            text=await types.FormattedText._parse(client, answer.text),
        )
