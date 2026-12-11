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

from ...file_id import FileId
from .inline_query_result import InlineQueryResult

if TYPE_CHECKING:
    import pyrogram
    from pyrogram import enums, types


class InlineQueryResultCachedMpeg4Gif(InlineQueryResult):
    """A silent H.264/MPEG-4 animation stored on Telegram's servers.

    Parameters:
        mpeg4_file_id (``str``):
            Telegram file identifier for the animation.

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
        mpeg4_file_id: str,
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
        self.mpeg4_file_id = mpeg4_file_id

    async def write(self, client: pyrogram.Client):
        file_id = FileId.decode(self.mpeg4_file_id)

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

        return raw.types.InputBotInlineResultDocument(
            id=self.id,
            type="gif",
            title=self.title,
            document=raw.types.InputDocument(
                id=file_id.media_id,
                access_hash=file_id.access_hash,
                file_reference=file_id.file_reference,
            ),
            send_message=send_message,
        )
