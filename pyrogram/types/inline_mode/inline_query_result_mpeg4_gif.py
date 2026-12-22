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

from pyrogram import raw, utils

from .inline_query_result import InlineQueryResult

if TYPE_CHECKING:
    import pyrogram
    from pyrogram import enums, types


class InlineQueryResultMpeg4Gif(InlineQueryResult):
    """A link to a silent H.264/MPEG-4 animation.

    Parameters:
        mpeg4_url (``str``):
            URL of the animation.

        thumbnail_url (``str``):
            URL of a JPEG, GIF, or MPEG-4 thumbnail.

        mpeg4_width (``int``, *optional*):
            Width of the animation.

        mpeg4_height (``int``, *optional*):
            Height of the animation.

        mpeg4_duration (``int``, *optional*):
            Duration of the animation in seconds.

        thumbnail_mime_type (``str``, *optional*):
            MIME type of the thumbnail: "image/jpeg", "image/gif", or "video/mp4".
            Defaults to "image/jpeg".

        id (``str``, *optional*):
            Unique result identifier, 1-64 bytes. Defaults to a randomly generated UUID4.

        title (``str``, *optional*):
            Title for the result.

        caption (``str``, *optional*):
            Caption, up to 1024 characters after entity parsing.

        parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
            Mode for parsing the caption. Defaults to the client's parse mode.

        caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
            Caption entities to use instead of *parse_mode*.

        show_caption_above_media (``bool``, *optional*):
            Pass True to display the caption above the animation.

        reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
            Inline keyboard attached to the message.

        input_message_content (:obj:`~pyrogram.types.InputMessageContent`, *optional*):
            Content to send instead of the animation.
    """

    def __init__(
        self,
        mpeg4_url: str,
        thumbnail_url: str,
        mpeg4_width: int = 0,
        mpeg4_height: int = 0,
        mpeg4_duration: int = 0,
        thumbnail_mime_type: str = "image/jpeg",
        id: str | None = None,
        title: str | None = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        show_caption_above_media: bool = False,
        reply_markup: types.InlineKeyboardMarkup | None = None,
        input_message_content: types.InputMessageContent | None = None,
    ):
        super().__init__("mpeg4_gif", id, input_message_content, reply_markup)
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.mpeg4_url = mpeg4_url
        self.mpeg4_width = mpeg4_width
        self.mpeg4_height = mpeg4_height
        self.mpeg4_duration = mpeg4_duration
        self.thumbnail_url = thumbnail_url
        self.thumbnail_mime_type = thumbnail_mime_type

    async def write(self, client: pyrogram.Client):
        attributes = []
        if self.mpeg4_width > 0 and self.mpeg4_height > 0:
            attributes.append(
                raw.types.DocumentAttributeVideo(
                    w=self.mpeg4_width, h=self.mpeg4_height, duration=self.mpeg4_duration
                )
            )
        content = raw.types.InputWebDocument(
            url=self.mpeg4_url, size=0, mime_type="video/mp4", attributes=attributes
        )
        if self.input_message_content:
            send_message = await self.input_message_content.write(client, self.reply_markup)
        else:
            message, entities = (
                await utils.parse_text_entities(
                    client, self.caption, self.parse_mode, self.caption_entities
                )
            ).values()
            send_message = raw.types.InputBotInlineMessageMediaAuto(
                message=message,
                entities=entities,
                invert_media=self.show_caption_above_media,
                reply_markup=await self.reply_markup.write(client) if self.reply_markup else None,
            )

        return raw.types.InputBotInlineResult(
            id=self.id,
            type="gif",
            title=self.title,
            content=content,
            thumb=raw.types.InputWebDocument(
                url=self.thumbnail_url, size=0, mime_type=self.thumbnail_mime_type, attributes=[]
            ),
            send_message=send_message,
        )
