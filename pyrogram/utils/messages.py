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

import logging

import pyrogram
from pyrogram import enums, raw, types
from pyrogram.errors import ChannelInvalid, ChannelPrivate, MessageIdsEmpty

from .peers import chats_by_id, get_channel_id, get_peer_id, get_raw_peer_id, users_by_id
from .text import parse_text_entities

log = logging.getLogger(__name__)


async def _fetch_reply(
    client: pyrogram.Client,
    *,
    reply_header: raw.types.MessageReplyHeader,
    chat_id: int,
    replies: int,
) -> types.Message | None:
    reply_chat_id = (
        get_peer_id(reply_header.reply_to_peer_id) if reply_header.reply_to_peer_id else chat_id
    )

    try:
        return await client.get_messages(
            chat_id=reply_chat_id,
            message_ids=reply_header.reply_to_msg_id,
            replies=replies - 1,
        )
    # A reply in a chat the user cannot read leaves only that message without it,
    #  as `Message._parse` does for a single message.
    except (ChannelPrivate, ChannelInvalid, MessageIdsEmpty) as e:
        log.debug(
            "Reply %s in chat %s not fetched: %s",
            reply_header.reply_to_msg_id,
            reply_chat_id,
            e,
        )

        return None


async def _fetch_replies(
    client: pyrogram.Client,
    *,
    messages_with_replies: dict[int, raw.types.MessageReplyHeader],
    chat_id: int,
    replies: int,
) -> dict[int, types.Message | None]:
    if not messages_with_replies:
        return {}

    is_all_replies_in_same_chat = not any(
        reply_header.reply_to_peer_id for reply_header in messages_with_replies.values()
    )

    if is_all_replies_in_same_chat:
        fetched_replies = await client.get_messages(
            chat_id=chat_id,
            message_ids=list(messages_with_replies.keys()),
            reply=True,
            replies=replies - 1,
        )

        replies_by_id = {reply.id: reply for reply in fetched_replies}

        return {
            message_id: replies_by_id[reply_header.reply_to_msg_id]
            for message_id, reply_header in messages_with_replies.items()
            if reply_header.reply_to_msg_id in replies_by_id
        }

    return {
        message_id: await _fetch_reply(
            client=client,
            reply_header=reply_header,
            chat_id=chat_id,
            replies=replies,
        )
        for message_id, reply_header in messages_with_replies.items()
    }


async def parse_messages(
    client: pyrogram.Client,
    messages: raw.base.messages.Messages | raw.types.feed.FeedMessages | raw.base.Updates,
    replies: int = 1,
) -> list[types.Message]:
    users = users_by_id(getattr(messages, "users", None) or [])
    chats = chats_by_id(getattr(messages, "chats", None) or [])
    topics = {i.id: i for i in getattr(messages, "topics", None) or []}

    parsed_messages = []

    if isinstance(
        messages,
        (
            raw.types.feed.FeedMessages,
            raw.types.messages.ChannelMessages,
            raw.types.messages.Messages,
            raw.types.messages.MessagesNotModified,
            raw.types.messages.MessagesSlice,
        ),
    ):
        if not messages.messages:
            return types.List()

        for message in messages.messages:
            parsed_messages.append(
                await types.Message._parse(
                    client=client,
                    message=message,
                    users=users,
                    chats=chats,
                    topics=topics,
                    replies=0,
                )
            )

        if replies:
            messages_with_replies = {}
            messages_with_story_replies = {}

            for m in messages.messages:
                if isinstance(m, raw.types.MessageEmpty):
                    continue

                if (
                    isinstance(m.reply_to, raw.types.MessageReplyHeader)
                    and m.reply_to.reply_to_msg_id is not None
                ):
                    messages_with_replies[m.id] = m.reply_to

                if m.reply_to and isinstance(m.reply_to, raw.types.MessageReplyStoryHeader):
                    messages_with_story_replies[m.id] = m.reply_to

            # We need a chat id, but some messages might be empty (no chat attribute available)
            #  Scan until we find a message with a chat available; only a fetched reply needs it
            chat_id = next(
                (
                    message.chat.id
                    for message in parsed_messages
                    if message.chat and message.chat.id is not None
                ),
                0,
            )

            reply_messages = await _fetch_replies(
                client=client,
                messages_with_replies=messages_with_replies,
                chat_id=chat_id,
                replies=replies,
            )

            for message in parsed_messages:
                message.reply_to_message = reply_messages.get(message.id)
    else:
        for u in getattr(messages, "updates", []):
            if isinstance(
                u,
                (
                    raw.types.UpdateNewMessage,
                    raw.types.UpdateNewChannelMessage,
                    raw.types.UpdateNewScheduledMessage,
                    raw.types.UpdateBotNewBusinessMessage,
                    raw.types.UpdateNewEphemeralMessage,
                    raw.types.UpdateEditMessage,
                    raw.types.UpdateEditChannelMessage,
                    raw.types.UpdateEditEphemeralMessage,
                ),
            ):
                parsed_messages.append(
                    await types.Message._parse(
                        client,
                        u.message,
                        users,
                        chats,
                        is_scheduled=isinstance(u, raw.types.UpdateNewScheduledMessage),
                        business_connection_id=getattr(u, "connection_id", None),
                        raw_reply_to_message=getattr(u, "reply_to_message", None),
                        replies=replies,
                    )
                )

    return types.List(parsed_messages)


async def parse_deleted_messages(client, update, users, chats) -> list[types.Message]:
    is_ephemeral = isinstance(update, raw.types.UpdateDeleteEphemeralMessages)

    messages = update.ids if is_ephemeral else update.messages
    channel_id = getattr(update, "channel_id", None)
    peer = getattr(update, "peer", None)

    chat = None

    if channel_id:
        chat = types.Chat(id=get_channel_id(channel_id), type=enums.ChatType.CHANNEL, client=client)
    if peer:
        chat_id = get_raw_peer_id(peer)
        if chat_id:
            if isinstance(peer, raw.types.PeerUser):
                raw_user = users.get(chat_id)
                chat = (
                    await types.Chat._parse_user_chat(client, raw_user)
                    if raw_user is not None
                    else None
                )

            elif isinstance(peer, raw.types.PeerChat):
                raw_chat = chats.get(chat_id)
                chat = (
                    await types.Chat._parse_chat_chat(client, raw_chat)
                    if raw_chat is not None
                    else None
                )

            else:
                chat = await types.Chat._parse_channel_chat(client, chats[chat_id])

    parsed_messages = [
        types.Message(
            id=0 if is_ephemeral else message,
            ephemeral_message_id=message if is_ephemeral else None,
            chat=chat,
            business_connection_id=getattr(update, "connection_id", None),
            client=client,
        )
        for message in messages
    ]

    return types.List(parsed_messages)


async def get_reply_to(
    client: pyrogram.Client,
    reply_parameters: types.ReplyParameters | None = None,
    message_thread_id: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> raw.base.InputReplyTo | None:
    """Get InputReply for reply_to argument"""
    if reply_parameters:
        if reply_parameters.chat_id and reply_parameters.story_id:
            return raw.types.InputReplyToStory(
                peer=await client.resolve_peer(reply_parameters.chat_id),
                story_id=reply_parameters.story_id,
            )

        if reply_parameters.message_id:
            message = None
            entities = None
            quote_rich = None

            if reply_parameters.quote_rich_texts:
                quote_rich = [
                    await types.RichText._write(client, text)
                    for text in reply_parameters.quote_rich_texts
                ]
            elif reply_parameters.quote:
                message, entities = (
                    await parse_text_entities(
                        client,
                        reply_parameters.quote,
                        reply_parameters.quote_parse_mode,
                        reply_parameters.quote_entities,
                    )
                ).values()

            return raw.types.InputReplyToMessage(
                reply_to_msg_id=reply_parameters.message_id,
                top_msg_id=message_thread_id,
                reply_to_peer_id=await client.resolve_peer(reply_parameters.chat_id),
                quote_text=message,
                quote_entities=entities,
                quote_rich=quote_rich,
                quote_offset=reply_parameters.quote_position,
                monoforum_peer_id=await client.resolve_peer(direct_messages_topic_id),
                todo_item_id=reply_parameters.checklist_task_id,
                poll_option=reply_parameters.poll_option_id.encode()
                if reply_parameters.poll_option_id is not None
                else None,
            )

        if reply_parameters.ephemeral_message_id:
            return raw.types.InputReplyToEphemeralMessage(id=reply_parameters.ephemeral_message_id)

    if message_thread_id:
        return raw.types.InputReplyToMessage(reply_to_msg_id=message_thread_id)

    if direct_messages_topic_id:
        return raw.types.InputReplyToMonoForum(
            monoforum_peer_id=await client.resolve_peer(direct_messages_topic_id)
        )

    return None
