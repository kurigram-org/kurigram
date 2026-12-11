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
from pyrogram import enums, raw, types

from ..object import Object


class NewsfeedSponsoredMessage(Object):
    """A sponsored message in the newsfeed.

    Parameters:
        id (``bytes``):
            Unique identifier used to view, click or report the ad.

        title (``str``):
            Ad title.

        text (``str``):
            Ad text.

        url (``str``):
            Destination URL.

        button_text (``str``):
            Text of the ad button.

        is_recommended (``bool``):
            Whether the ad should be labeled as recommended.

        can_be_reported (``bool``):
            Whether the ad can be reported.

        entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
            Entities in the ad text.

        photo (:obj:`~pyrogram.types.Photo`, *optional*):
            Photo of the sponsor.

        media (:obj:`~pyrogram.types.Photo` | :obj:`~pyrogram.types.Animation` | :obj:`~pyrogram.types.Video`, *optional*):
            Attached photo, animation or video.

        accent_color_id (``int``, *optional*):
            Identifier of the accent color of the ad.

        background_custom_emoji_id (``str``, *optional*):
            Unique identifier of the custom emoji used in the ad background.

        sponsor_info (``str``, *optional*):
            Information about the sponsor.

        additional_info (``str``, *optional*):
            Additional information about the ad.

        min_display_duration (``int``, *optional*):
            Minimum display duration in seconds.

        max_display_duration (``int``, *optional*):
            Maximum display duration in seconds.
    """

    def __init__(
        self,
        *,
        id: bytes,
        title: str,
        text: str,
        url: str,
        button_text: str,
        is_recommended: bool,
        can_be_reported: bool,
        entities: list[types.MessageEntity] | None = None,
        photo: types.Photo | None = None,
        media: types.Photo | types.Animation | types.Video | None = None,
        accent_color_id: int | None = None,
        background_custom_emoji_id: str | None = None,
        sponsor_info: str | None = None,
        additional_info: str | None = None,
        min_display_duration: int | None = None,
        max_display_duration: int | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.title = title
        self.text = text
        self.url = url
        self.button_text = button_text
        self.is_recommended = is_recommended
        self.can_be_reported = can_be_reported
        self.entities = entities
        self.photo = photo
        self.media = media
        self.accent_color_id = accent_color_id
        self.background_custom_emoji_id = background_custom_emoji_id
        self.sponsor_info = sponsor_info
        self.additional_info = additional_info
        self.min_display_duration = min_display_duration
        self.max_display_duration = max_display_duration

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        message: raw.types.SponsoredMessage,
        users: dict[int, raw.base.User],
    ) -> NewsfeedSponsoredMessage:
        entities = types.List()
        for entity in message.entities or []:
            parsed = await types.MessageEntity._parse(client, entity, users)
            if parsed is not None:
                entities.append(parsed)

        accent_color_id = None
        if isinstance(message.color, raw.types.PeerColor):
            accent_color_id = message.color.color
        elif isinstance(message.color, raw.types.PeerColorCollectible):
            accent_color_id = message.color.accent_color

        background_emoji_id = getattr(message.color, "background_emoji_id", None)

        return NewsfeedSponsoredMessage(
            id=message.random_id,
            title=message.title,
            text=message.message,
            url=message.url,
            button_text=message.button_text,
            is_recommended=bool(message.recommended),
            can_be_reported=bool(message.can_report),
            entities=entities or None,
            photo=types.Photo._parse(client, message.photo)
            if isinstance(message.photo, raw.types.Photo)
            else None,
            media=NewsfeedSponsoredMessage._parse_media(client, message.media),
            accent_color_id=accent_color_id,
            background_custom_emoji_id=str(background_emoji_id) if background_emoji_id else None,
            sponsor_info=message.sponsor_info,
            additional_info=message.additional_info,
            min_display_duration=message.min_display_duration,
            max_display_duration=message.max_display_duration,
        )

    @staticmethod
    def _parse_media(
        client: pyrogram.Client, media: raw.base.MessageMedia | None
    ) -> types.Photo | types.Animation | types.Video | None:
        if isinstance(media, raw.types.MessageMediaPhoto) and isinstance(
            media.photo, raw.types.Photo
        ):
            return types.Photo._parse(client, media.photo, media.ttl_seconds)

        if isinstance(media, raw.types.MessageMediaDocument) and isinstance(
            media.document, raw.types.Document
        ):
            document = media.document
            attributes = {type(attribute): attribute for attribute in document.attributes}
            file_name = getattr(
                attributes.get(raw.types.DocumentAttributeFilename), "file_name", None
            )
            video = attributes.get(raw.types.DocumentAttributeVideo)

            if raw.types.DocumentAttributeAnimated in attributes:
                return types.Animation._parse(client, document, video, file_name)

            if video:
                return types.Video._parse(
                    client,
                    document,
                    video,
                    file_name,
                    media.ttl_seconds,
                    media.video_cover,
                    media.video_timestamp,
                    media.alt_documents,
                )

        return None


class NewsfeedSponsoredMessages(Object):
    """Sponsored messages and their positions in the newsfeed.

    Parameters:
        messages (List of :obj:`~pyrogram.types.NewsfeedSponsoredMessage`):
            Sponsored messages to be displayed.

        messages_before_first (``int``):
            Number of posts to show before the first ad.

        messages_between (``int``):
            Number of posts to show between ads.
    """

    def __init__(
        self,
        *,
        messages: list[NewsfeedSponsoredMessage],
        messages_before_first: int,
        messages_between: int,
    ) -> None:
        super().__init__()
        self.messages = messages
        self.messages_before_first = messages_before_first
        self.messages_between = messages_between

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        result: raw.base.messages.SponsoredMessages,
        users: dict[int, raw.base.User],
    ) -> NewsfeedSponsoredMessages:
        if isinstance(result, raw.types.messages.SponsoredMessagesEmpty):
            return NewsfeedSponsoredMessages(
                messages=types.List(), messages_before_first=0, messages_between=0
            )

        spacing = result.posts_between or 0
        return NewsfeedSponsoredMessages(
            messages=types.List(
                [
                    await NewsfeedSponsoredMessage._parse(client, message, users)
                    for message in result.messages
                ]
            ),
            messages_before_first=result.first_after_posts
            if result.first_after_posts is not None
            else spacing,
            messages_between=spacing,
        )


class SponsoredMessageReportOption(Object):
    """An option offered when reporting a sponsored message.

    Parameters:
        text (``str``):
            Text of the option.

        id (``bytes``):
            Identifier to pass back as the report option.
    """

    def __init__(self, *, text: str, id: bytes) -> None:
        super().__init__()
        self.text = text
        self.id = id


class SponsoredMessageReportResult(Object):
    """Result of reporting a sponsored message.

    Parameters:
        status (:obj:`~pyrogram.enums.SponsoredMessageReportStatus`):
            Status of the report.

        title (``str``, *optional*):
            Title of the options to display.

        options (List of :obj:`~pyrogram.types.SponsoredMessageReportOption`, *optional*):
            Options to choose from when more input is required.
    """

    def __init__(
        self,
        *,
        status: enums.SponsoredMessageReportStatus,
        title: str | None = None,
        options: list[SponsoredMessageReportOption] | None = None,
    ) -> None:
        super().__init__()
        self.status = status
        self.title = title
        self.options = options

    @staticmethod
    def _parse(
        result: raw.base.channels.SponsoredMessageReportResult,
    ) -> SponsoredMessageReportResult:
        if isinstance(result, raw.types.channels.SponsoredMessageReportResultChooseOption):
            return SponsoredMessageReportResult(
                status=enums.SponsoredMessageReportStatus.OPTION_REQUIRED,
                title=result.title,
                options=types.List(
                    SponsoredMessageReportOption(text=option.text, id=option.option)
                    for option in result.options
                ),
            )
        if isinstance(result, raw.types.channels.SponsoredMessageReportResultAdsHidden):
            return SponsoredMessageReportResult(
                status=enums.SponsoredMessageReportStatus.ADS_HIDDEN
            )
        return SponsoredMessageReportResult(status=enums.SponsoredMessageReportStatus.REPORTED)
