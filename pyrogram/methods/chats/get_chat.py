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
from pyrogram.errors import PeerIdInvalid


class GetChat:
    async def get_chat(
        self: pyrogram.Client, chat_id: int | str, force_full: bool = True
    ) -> types.Chat:
        """Get up to date information about a chat.

        Information include current name of the user for one-on-one conversations, current username of a user, group or
        channel, etc.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                Unique identifier for the target chat in form of a *t.me/joinchat/* link, identifier (int) or username
                of the target channel/supergroup (in the format @username).

            force_full (``bool``, *optional*):
                Pass False, if you don't need to fetch full chat information.
                Defaults to True.

        Returns:
            :obj:`~pyrogram.types.Chat`: On success, if you've already joined the chat, a chat object is
            returned, otherwise, a chat preview object is returned.

        Raises:
            ValueError: In case the chat invite link points to a chat you haven't joined yet.
            PeerIdInvalid: In case *chat_id* can't be resolved, or *force_full* is False and the
                server answers with an empty peer, which is what a chat this account can no longer
                see comes back as. The identifier is on the error's ``value``.
            UsernameNotOccupied: In case *chat_id* is a username nobody has.
            PhoneNotOccupied: In case *chat_id* is a phone number nobody has.

        Example:
            .. code-block:: python

                chat = await app.get_chat("pyrogram")
                print(chat)
        """
        match = self.INVITE_LINK_RE.match(str(chat_id))

        if match:
            r = await self.invoke(raw.functions.messages.CheckChatInvite(hash=match.group(1)))

            if isinstance(r, raw.types.ChatInvite):
                return await types.Chat._parse_preview(self, r)

            await self.fetch_peers([r.chat])

            if isinstance(r.chat, raw.types.Chat):
                chat_id = -r.chat.id

            if isinstance(r.chat, raw.types.Channel):
                chat_id = utils.get_channel_id(r.chat.id)

        if not force_full:
            chats = await self.get_chats([chat_id])

            # `get_chats()` leaves out an identifier the server answered an empty peer for, which
            #  is what a chat this account can no longer see comes back as. The caller asked for
            #  one chat, so there is nothing to hand back and nothing it could do with the gap.
            if not chats:
                raise PeerIdInvalid(value=chat_id)

            return chats[0]

        peer = await self.resolve_peer(chat_id)

        if isinstance(peer, (raw.types.InputPeerChannel, raw.types.InputPeerChannelFromMessage)):
            chat_full = await self.invoke(
                raw.functions.channels.GetFullChannel(channel=utils.get_input_channel(peer))
            )
        elif isinstance(
            peer,
            (
                raw.types.InputPeerUser,
                raw.types.InputPeerSelf,
                raw.types.InputPeerUserFromMessage,
            ),
        ):
            chat_full = await self.invoke(
                raw.functions.users.GetFullUser(id=utils.get_input_user(peer))
            )
        else:
            chat_full = await self.invoke(raw.functions.messages.GetFullChat(chat_id=peer.chat_id))

        return await types.Chat._parse_full(self, chat_full)
