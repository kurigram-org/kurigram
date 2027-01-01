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
from pyrogram import raw, types, utils

from ..object import Object
from ..update import Update


class ChatBoostUpdated(Object, Update):
    """A channel/supergroup boost has changed (bots only).

    Parameters:
        chat (:obj:`~pyrogram.types.Chat`):
            The chat where boost was changed.

        boost (:obj:`~pyrogram.types.ChatBoost`):
            New boost information.
    """

    def __init__(
        self, *, client: pyrogram.Client | None = None, chat: types.Chat, boost: types.ChatBoost
    ):
        super().__init__(client)

        self.chat = chat
        self.boost = boost

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        update: raw.types.UpdateBotChatBoost,
        users: dict[int, raw.types.User],
        chats: dict[int, raw.types.Channel],
    ) -> ChatBoostUpdated:
        raw_chat = chats.get(utils.get_raw_peer_id(update.peer))

        return ChatBoostUpdated(
            chat=await types.Chat._parse_channel_chat(client, raw_chat)
            if raw_chat is not None
            else None,
            boost=await types.ChatBoost._parse(client, update.boost, users),
            client=client,
        )
