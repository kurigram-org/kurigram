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

from typing import Final

import pyrogram
from pyrogram import raw, enums, types

_ACTIONS: Final[dict[enums.ChatAction, type[types.ChatAction]]] = {
    enums.ChatAction.TYPING: types.ChatActionTyping,
    enums.ChatAction.UPLOAD_PHOTO: types.ChatActionUploadPhoto,
    enums.ChatAction.RECORD_VIDEO: types.ChatActionRecordVideo,
    enums.ChatAction.UPLOAD_VIDEO: types.ChatActionUploadVideo,
    enums.ChatAction.RECORD_AUDIO: types.ChatActionRecordAudio,
    enums.ChatAction.UPLOAD_AUDIO: types.ChatActionUploadAudio,
    enums.ChatAction.UPLOAD_DOCUMENT: types.ChatActionUploadDocument,
    enums.ChatAction.FIND_LOCATION: types.ChatActionFindLocation,
    enums.ChatAction.RECORD_VIDEO_NOTE: types.ChatActionRecordVideoNote,
    enums.ChatAction.UPLOAD_VIDEO_NOTE: types.ChatActionUploadVideoNote,
    enums.ChatAction.PLAYING: types.ChatActionPlaying,
    enums.ChatAction.CHOOSE_CONTACT: types.ChatActionChooseContact,
    enums.ChatAction.SPEAKING: types.ChatActionSpeaking,
    enums.ChatAction.IMPORT_HISTORY: types.ChatActionImportHistory,
    enums.ChatAction.CHOOSE_STICKER: types.ChatActionChooseSticker,
    enums.ChatAction.CANCEL: types.ChatActionCancel,
}


class SendChatAction:
    async def send_chat_action(
        self: pyrogram.Client,
        chat_id: int | str,
        action: enums.ChatAction | types.ChatAction,
        business_connection_id: str | None = None,
    ) -> bool:
        """Tell the other party that something is happening on your side.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            action (:obj:`~pyrogram.enums.ChatAction` | :obj:`~pyrogram.types.ChatAction`):
                Type of action to broadcast. An enum member broadcasts the action with its default
                fields; a :obj:`~pyrogram.types.ChatAction` instance carries the fields the caller
                chose, and is the only way to send the actions that require them, such as
                :obj:`~pyrogram.types.ChatActionEmojiInteraction`.

            business_connection_id (``str``, *optional*):
                Unique identifier of the business connection on behalf of which the message will be sent.

        Returns:
            ``bool``: On success, True is returned.

        Example:
            .. code-block:: python

                from pyrogram import enums, types

                # Send "typing" chat action
                await app.send_chat_action(chat_id, enums.ChatAction.TYPING)

                # Send "upload_video" chat action with an explicit progress
                await app.send_chat_action(chat_id, types.ChatActionUploadVideo(progress=42))

                # Report two taps on an animated emoji sent in message 1234
                await app.send_chat_action(
                    chat_id,
                    types.ChatActionEmojiInteraction(
                        "👍",
                        message_id=1234,
                        interaction='{"v": 1, "a": [{"i": 1, "t": 0.0}, {"i": 3, "t": 0.4}]}',
                    ),
                )

                # Acknowledge the animation the other party sent back
                await app.send_chat_action(chat_id, types.ChatActionEmojiInteractionSeen("👍"))

                # Cancel any current chat action
                await app.send_chat_action(chat_id, enums.ChatAction.CANCEL)
        """

        if isinstance(action, enums.ChatAction):
            action = _ACTIONS[action]()

        return await self.invoke(
            raw.functions.messages.SetTyping(
                peer=await self.resolve_peer(chat_id),
                action=action.write(),
            ),
            business_connection_id=business_connection_id,
        )
