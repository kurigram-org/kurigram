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

from typing import TYPE_CHECKING

import pyrogram
from pyrogram import raw, types, utils

from ..object import Object
from ..update import Update

if TYPE_CHECKING:
    from datetime import datetime


class ChatMemberUpdated(Object, Update):
    """Represents changes in the status of a chat member.

    Parameters:
        chat (:obj:`~pyrogram.types.Chat`):
            Chat the user belongs to.

        from_user (:obj:`~pyrogram.types.User`, *optional*):
            Performer of the action, which resulted in the change.

        date (:py:obj:`~datetime.datetime`):
            Date the change was done.

        old_chat_member (:obj:`~pyrogram.types.ChatMember`, *optional*):
            Previous information about the chat member.

        new_chat_member (:obj:`~pyrogram.types.ChatMember`, *optional*):
            New information about the chat member.

        invite_link (:obj:`~pyrogram.types.ChatInviteLink`, *optional*):
            Chat invite link, which was used by the user to join the chat; for joining by invite link events only.

        via_join_request (``bool``, *optional*):
            True, if the user joined the chat after sending a join request and being approved by an administrator.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        chat: types.Chat,
        from_user: types.User | None,
        date: datetime,
        old_chat_member: types.ChatMember | None = None,
        new_chat_member: types.ChatMember | None = None,
        invite_link: types.ChatInviteLink | None = None,
        via_join_request: bool | None = None,
    ):
        super().__init__(client)

        self.chat = chat
        self.from_user = from_user
        self.date = date
        self.old_chat_member = old_chat_member
        self.new_chat_member = new_chat_member
        self.invite_link = invite_link
        self.via_join_request = via_join_request

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        update: raw.types.UpdateChatParticipant | raw.types.UpdateChannelParticipant,
        users: dict[int, raw.types.User],
        chats: dict[int, raw.types.Chat],
    ) -> ChatMemberUpdated:
        chat_id = (
            update.chat_id
            if isinstance(update, raw.types.UpdateChatParticipant)
            else update.channel_id
        )

        old_chat_member = None
        new_chat_member = None
        invite_link = None
        via_join_request = None

        if update.prev_participant:
            old_chat_member = await types.ChatMember._parse(
                client, update.prev_participant, users, chats
            )

        if update.new_participant:
            new_chat_member = await types.ChatMember._parse(
                client, update.new_participant, users, chats
            )

        if isinstance(update.invite, raw.types.ChatInviteExported):
            invite_link = await types.ChatInviteLink._parse(client, update.invite, users)

        if isinstance(update.invite, raw.types.ChatInvitePublicJoinRequests):
            via_join_request = True

        raw_from_user = users.get(update.actor_id)

        return ChatMemberUpdated(
            chat=await types.Chat._parse_chat(client, chats[chat_id]),
            from_user=await types.User._parse(client, raw_from_user)
            if raw_from_user is not None
            else None,
            date=utils.timestamp_to_datetime(update.date),
            old_chat_member=old_chat_member,
            new_chat_member=new_chat_member,
            invite_link=invite_link,
            via_join_request=via_join_request,
            client=client,
        )
