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
from pyrogram import raw, types
from pyrogram.errors import ChannelInvalid

from ..object import Object

if TYPE_CHECKING:
    from datetime import datetime


class NewsfeedPosition(Object):
    """Position of a channel post in the newsfeed.

    Parameters:
        date (:py:obj:`~datetime.datetime`):
            Date of the post.

        chat_id (``int`` | ``str``):
            Unique identifier (int) or username (str) of the channel.

        message_id (``int``):
            Identifier of the post within the channel.
    """

    def __init__(self, *, date: datetime, chat_id: int | str, message_id: int) -> None:
        super().__init__()
        self.date = date
        self.chat_id = chat_id
        self.message_id = message_id

    async def write(self, client: pyrogram.Client) -> raw.types.FeedPosition:
        peer = await client.resolve_peer(self.chat_id)

        if not isinstance(
            peer, (raw.types.InputPeerChannel, raw.types.InputPeerChannelFromMessage)
        ):
            raise ChannelInvalid

        return raw.types.FeedPosition(
            date=int(self.date.timestamp()),
            peer=raw.types.PeerChannel(channel_id=peer.channel_id),
            id=self.message_id,
        )


class NewsfeedItemMessage(Object):
    """A recommended channel post.

    Parameters:
        message (:obj:`~pyrogram.types.Message`):
            The recommended post.

        recommendation_rank (``int``):
            One-based position of the post among the recommended messages.
    """

    def __init__(self, *, message: types.Message, recommendation_rank: int) -> None:
        super().__init__()
        self.message = message
        self.recommendation_rank = recommendation_rank


class NewsfeedItemMessageAlbum(Object):
    """A group of posts returned as one recommendation.

    Parameters:
        messages (List of :obj:`~pyrogram.types.Message`):
            Posts belonging to the group.

        first_recommendation_rank (``int``):
            One-based position of the first post among the recommended messages.
    """

    def __init__(self, *, messages: list[types.Message], first_recommendation_rank: int) -> None:
        super().__init__()
        self.messages = messages
        self.first_recommendation_rank = first_recommendation_rank


class NewsfeedItemInterestCategories(Object):
    """A prompt to select interest categories in the recommendations feed."""


class NewsfeedRecommendations(Object):
    """Recommendations returned by the newsfeed.

    Parameters:
        items (List of :obj:`~pyrogram.types.NewsfeedItemMessage` | :obj:`~pyrogram.types.NewsfeedItemMessageAlbum` | :obj:`~pyrogram.types.NewsfeedItemInterestCategories`):
            Recommended posts, groups of posts and prompts to select interests, in display order.

        recommendation_id (``int``, *optional*):
            Identifier of this recommendation result.
    """

    def __init__(
        self,
        *,
        items: list[
            NewsfeedItemMessage | NewsfeedItemMessageAlbum | NewsfeedItemInterestCategories
        ],
        recommendation_id: int | None = None,
    ) -> None:
        super().__init__()
        self.items = items
        self.recommendation_id = recommendation_id

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        result: raw.types.feed.ForYouFeed,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
    ) -> NewsfeedRecommendations:
        items = types.List()
        rank = 1

        for item in result.items:
            if isinstance(item, raw.types.FeedItemMessage):
                message = await types.Message._parse(client, item.message, users, chats, replies=0)
                items.append(NewsfeedItemMessage(message=message, recommendation_rank=rank))
                rank += 1
            elif isinstance(item, raw.types.FeedItemMessageGroup):
                messages = types.List(
                    [
                        await types.Message._parse(client, post, users, chats, replies=0)
                        for post in item.messages
                    ]
                )
                items.append(
                    NewsfeedItemMessageAlbum(messages=messages, first_recommendation_rank=rank)
                )
                rank += len(messages)
            elif isinstance(item, raw.types.FeedItemInterestCategories):
                items.append(NewsfeedItemInterestCategories())

        return NewsfeedRecommendations(items=items, recommendation_id=result.recommendation_id)


class NewsfeedInterestCategory(Object):
    """An interest category used to recommend posts in the newsfeed.

    Parameters:
        id (``int``):
            Category identifier.

        title (``str``):
            Category title.

        emoji (``str``, *optional*):
            Emoji for the category.

        custom_emoji_id (``str``, *optional*):
            Custom emoji identifier for the category.
    """

    def __init__(
        self,
        *,
        id: int,
        title: str,
        emoji: str | None = None,
        custom_emoji_id: str | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.title = title
        self.emoji = emoji
        self.custom_emoji_id = custom_emoji_id


class NewsfeedInterestCategories(Object):
    """Available newsfeed interests and the current user's selection.

    Parameters:
        categories (List of :obj:`~pyrogram.types.NewsfeedInterestCategory`):
            Available categories.

        selected_category_ids (List of ``int``):
            Identifiers of the selected categories.
    """

    def __init__(
        self, *, categories: list[NewsfeedInterestCategory], selected_category_ids: list[int]
    ) -> None:
        super().__init__()
        self.categories = categories
        self.selected_category_ids = selected_category_ids

    @staticmethod
    def _parse(result: raw.base.feed.InterestCategories) -> NewsfeedInterestCategories:
        if isinstance(result, raw.types.feed.InterestCategoriesNotModified):
            return NewsfeedInterestCategories(
                categories=types.List(), selected_category_ids=types.List()
            )

        return NewsfeedInterestCategories(
            categories=types.List(
                NewsfeedInterestCategory(
                    id=category.id,
                    title=category.title,
                    emoji=category.emoji,
                    custom_emoji_id=str(category.emoji_document_id)
                    if category.emoji_document_id
                    else None,
                )
                for category in result.categories
            ),
            selected_category_ids=types.List(result.selected),
        )
