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

from ..object import Object


class EphemeralMessageParameters(Object):
    """Describes the parameters of an ephemeral message to be sent.

    Parameters:
        receiver_user_id (``int`` | ``str``, *optional*):
            Identifier (int) or username (str) of the user who will receive the message.
            It is not guaranteed that the user will receive the message, especially if they are offline.
            Required unless the message is an ephemeral reply to a callback query.
            If omitted, the *chat_id* of the method is ignored.
            If passed together with *callback_query_id*, it must be the user who pressed the button.
            Must be omitted for messages sent in chats where the bot isn't a member, unless the message is a reply to an ephemeral message.
            See `here <https://core.telegram.org/bots/api#ephemeral-messages-and-commands>`__ for more details.

        callback_query_id (``str``, *optional*):
            Identifier of the callback query which triggered the message, if any.
            If passed without *receiver_user_id*, the message is sent as an ephemeral reply to the callback query and is shown only to the user who pressed the button.
            Ephemeral replies can't be sent to callback queries from messages in channel direct messages chats.
            The bot must still answer the callback query using :meth:`~pyrogram.Client.answer_callback_query`.

        replace_callback_query_message (``bool``, *optional*):
            Pass *True* if the ephemeral message must be shown in place of the original message.
            Must be *False* for callback queries from ephemeral messages, which must be edited using regular *edit_ephemeral_message…* methods.
    """

    def __init__(
        self,
        *,
        receiver_user_id: int | str | None = None,
        callback_query_id: str | None = None,
        replace_callback_query_message: bool | None = None,
    ):
        super().__init__()

        if receiver_user_id is None and callback_query_id is None:
            raise ValueError("Pass `receiver_user_id`, `callback_query_id` or both")

        self.receiver_user_id = receiver_user_id
        self.callback_query_id = callback_query_id
        self.replace_callback_query_message = replace_callback_query_message
