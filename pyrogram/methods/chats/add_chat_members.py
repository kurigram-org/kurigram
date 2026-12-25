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


class AddChatMembers:
    async def add_chat_members(
        self: pyrogram.Client,
        chat_id: int | str,
        user_ids: int | str | list[int | str],
        forward_limit: int = 100,
    ) -> list[types.FailedToAddMember]:
        """Add new chat members to a group, supergroup or channel.
        This method can't be used to join a chat. Members can't be added to a channel if it has more than 200 members.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                The group, supergroup or channel id

            user_ids (``int`` | ``str`` | List of ``int`` or ``str``):
                Users to add in the chat
                You can pass an ID (int), username (str) or phone number (str).
                Multiple users can be added by passing a list of IDs, usernames or phone numbers.

            forward_limit (``int``, *optional*):
                How many of the latest messages you want to forward to the new members. Pass 0 to forward none of them.
                Only applicable to basic groups (the argument is ignored for supergroups or channels).
                Defaults to 100 (max amount).

        Returns:
            List of :obj:`~pyrogram.types.FailedToAddMember`: On success, an empty list is returned, otherwise a list of :obj:`~pyrogram.types.FailedToAddMember` is returned.

        Example:
            .. code-block:: python

                # Add one member to a group or channel
                await app.add_chat_members(chat_id, user_id)

                # Add multiple members to a group or channel
                await app.add_chat_members(chat_id, [user_id1, user_id2, user_id3])

                # Change forward_limit (for basic groups only)
                await app.add_chat_members(chat_id, user_id, forward_limit=25)
        """
        peer = await self.resolve_peer(chat_id)

        if not isinstance(user_ids, list):
            user_ids = [user_ids]

        missing_invitees = []

        if isinstance(peer, raw.types.InputPeerChat):
            for user_id in user_ids:
                r = await self.invoke(
                    raw.functions.messages.AddChatUser(
                        chat_id=peer.chat_id,
                        user_id=utils.get_input_user_or_channel(await self.resolve_peer(user_id)),
                        fwd_limit=forward_limit,
                    )
                )

                missing_invitees.extend(r.missing_invitees)
        else:
            r = await self.invoke(
                raw.functions.channels.InviteToChannel(
                    channel=utils.get_input_user_or_channel(peer),
                    users=[
                        utils.get_input_user_or_channel(await self.resolve_peer(user_id))
                        for user_id in user_ids
                    ],
                )
            )

            missing_invitees.extend(r.missing_invitees)

        return types.List(types.FailedToAddMember._parse(inv) for inv in missing_invitees)
