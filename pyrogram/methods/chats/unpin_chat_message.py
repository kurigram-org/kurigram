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
from pyrogram import errors, raw, utils


class UnpinChatMessage:
    async def unpin_chat_message(
        self: pyrogram.Client,
        chat_id: int | str,
        message_id: int | None = None,
        business_connection_id: str | None = None,
    ) -> bool:
        """Unpin a message in a group, channel or your own chat.
        You must be an administrator in the chat for this to work and must have the "can_pin_messages" admin
        right in the supergroup or "can_edit_messages" admin right in the channel.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.

            message_id (``int``, *optional*):
                Identifier of a message to unpin.
                If not specified, the most recent pinned message (by sending date) will be unpinned.

            business_connection_id (``str``, *optional*):
                Unique identifier of the business connection on behalf of which the message will be unpinned.

        Returns:
            ``bool``: True on success.

        Example:
            .. code-block:: python

                await app.unpin_chat_message(chat_id, message_id)
        """
        peer = await self.resolve_peer(chat_id)

        if message_id is None and not business_connection_id:
            if isinstance(peer, utils.PEERS_WITH_A_CHANNEL_ID):
                full = await self.invoke(
                    raw.functions.channels.GetFullChannel(
                        channel=utils.get_input_user_or_channel(peer)
                    )
                )

                message_id = full.full_chat.pinned_msg_id
            elif isinstance(peer, raw.types.InputPeerChat):
                full = await self.invoke(raw.functions.messages.GetFullChat(chat_id=peer.chat_id))
                message_id = full.full_chat.pinned_msg_id
            else:
                full = await self.invoke(
                    raw.functions.users.GetFullUser(id=utils.get_input_user_or_channel(peer))
                )

                message_id = full.full_user.pinned_msg_id

            if not message_id:
                raise errors.MessageIdInvalid

        await self.invoke(
            raw.functions.messages.UpdatePinnedMessage(peer=peer, id=message_id, unpin=True),
            business_connection_id=business_connection_id,
        )

        return True
