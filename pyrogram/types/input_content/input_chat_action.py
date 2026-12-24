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


class InputChatAction(Object):
    """Content of a chat action that carries fields, sent with :meth:`~pyrogram.Client.send_chat_action`.

    An action without fields is a :obj:`~pyrogram.enums.ChatAction` member instead.

    It should be one of:

    - :obj:`~pyrogram.types.InputChatActionEmojiInteraction`
    - :obj:`~pyrogram.types.InputChatActionEmojiInteractionSeen`
    """

    def write(self) -> raw.base.SendMessageAction:
        raise NotImplementedError


class InputChatActionEmojiInteraction(InputChatAction):
    """Interacting with an animated emoji.

    Parameters:
        emoticon (``str``):
            The animated emoji that was clicked.

        message_id (``int``):
            Identifier of the message carrying the animated emoji that was clicked.

        interaction (``str``):
            JSON-serialized description of the taps, as `the animated emoji documentation
            <https://core.telegram.org/api/animated-emojis>`_ specifies it: ``v`` is the object
            version, currently ``1``, and ``a`` is an array of taps, each with ``i``, the 1-based
            index of the animation played, and ``t``, the seconds since the previous tap.
    """

    def __init__(
        self,
        emoticon: str,
        *,
        message_id: int,
        interaction: str,
    ) -> None:
        super().__init__()

        self.emoticon = emoticon
        self.message_id = message_id
        self.interaction = interaction

    def write(self) -> raw.types.SendMessageEmojiInteraction:
        return raw.types.SendMessageEmojiInteraction(
            emoticon=self.emoticon,
            msg_id=self.message_id,
            interaction=raw.types.DataJSON(data=self.interaction),
        )


class InputChatActionEmojiInteractionSeen(InputChatAction):
    """Watched an animated emoji interaction.

    Parameters:
        emoticon (``str``):
            The animated emoji the other party is interacting with.
    """

    def __init__(self, emoticon: str) -> None:
        super().__init__()

        self.emoticon = emoticon

    def write(self) -> raw.types.SendMessageEmojiInteractionSeen:
        return raw.types.SendMessageEmojiInteractionSeen(emoticon=self.emoticon)
