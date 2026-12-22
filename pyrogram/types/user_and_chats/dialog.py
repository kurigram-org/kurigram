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

from ... import utils
from ..object import Object


class Dialog(Object):
    """A user's dialog.

    Parameters:
        chat (:obj:`~pyrogram.types.Chat`, *optional*):
            Conversation the dialog belongs to.

        top_message (:obj:`~pyrogram.types.Message`):
            The last message sent in the dialog at this time.

        last_read_inbox_message_id (``int``):
            Identifier of the last read incoming message.

        last_read_outbox_message_id (``int``):
            Identifier of the last read outgoing message.

        unread_messages_count (``int``):
            Amount of unread messages in this dialog.

        unread_mentions_count (``int``):
            Amount of unread messages containing a mention in this dialog.

        unread_reactions_count (``int``):
            Amount of unread messages containing a reaction in this dialog.

        unread_poll_vote_count (``int``):
            Number of messages with unread poll votes in the chat.

        unread_mark (``bool``):
            True, if the dialog has the unread mark set.

        is_pinned (``bool``):
            True, if the dialog is pinned.

        folder_id (``int``, *optional*):
            Unique identifier (int) of the folder.

        ttl_period (``int``, *optional*):
            Time-to-live of all messages sent in this dialog (in seconds).

        raw (:obj:`~pyrogram.raw.types.Dialog`, *optional*):
            The raw object, as received from the Telegram API.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        chat: types.Chat | None,
        top_message: types.Message,
        last_read_inbox_message_id: int,
        last_read_outbox_message_id: int,
        unread_messages_count: int,
        unread_mentions_count: int,
        unread_reactions_count: int,
        unread_poll_vote_count: int,
        unread_mark: bool,
        is_pinned: bool,
        folder_id: int | None = None,
        ttl_period: int | None = None,
        raw: raw.types.Dialog | None = None,
    ):
        super().__init__(client)

        self.chat = chat
        self.top_message = top_message
        self.last_read_inbox_message_id = last_read_inbox_message_id
        self.last_read_outbox_message_id = last_read_outbox_message_id
        self.unread_messages_count = unread_messages_count
        self.unread_mentions_count = unread_mentions_count
        self.unread_reactions_count = unread_reactions_count
        self.unread_poll_vote_count = unread_poll_vote_count
        self.unread_mark = unread_mark
        self.is_pinned = is_pinned
        self.folder_id = folder_id
        self.ttl_period = ttl_period
        self.raw = raw

    @staticmethod
    async def _parse(client, dialog: raw.types.Dialog, messages, users, chats) -> Dialog:
        raw_chat = types.Chat._find_peer_chat(
            dialog.peer,
            users=users,
            chats=chats,
        )

        return Dialog(
            chat=await types.Chat._parse_chat(client, raw_chat) if raw_chat is not None else None,
            top_message=messages.get(utils.get_peer_id(dialog.peer)),
            last_read_inbox_message_id=dialog.read_inbox_max_id,
            last_read_outbox_message_id=dialog.read_outbox_max_id,
            unread_messages_count=dialog.unread_count,
            unread_mentions_count=dialog.unread_mentions_count,
            unread_reactions_count=dialog.unread_reactions_count,
            unread_poll_vote_count=dialog.unread_poll_votes_count,
            unread_mark=dialog.unread_mark,
            is_pinned=dialog.pinned,
            folder_id=getattr(dialog, "folder_id", None),
            ttl_period=getattr(dialog, "ttl_period", None),
            raw=dialog,
            client=client,
        )
