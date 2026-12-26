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
from pyrogram.raw.core import TLObject

from ..object import Object


def _collect_mentioned_user_ids(blocks: list[raw.base.PageBlock]) -> list[int]:
    user_ids: list[int] = []
    stack: list[TLObject] = list(blocks)

    while stack:
        current = stack.pop()

        if isinstance(current, raw.types.TextMentionName):
            user_ids.append(current.user_id)

        for slot in current.__slots__:
            value = getattr(current, slot)

            if isinstance(value, TLObject):
                stack.append(value)
            elif isinstance(value, list):
                stack.extend(item for item in value if isinstance(item, TLObject))

    return list(dict.fromkeys(user_ids))


class InputRichMessage(Object):
    """Describes a rich message to be sent.

    Exactly one of the fields *html*, *markdown*, or *blocks* must be used.

    Parameters:
        blocks (List of :obj:`~pyrogram.types.InputRichBlock`, *optional*):
            Content of the rich message to send described as a list of blocks.

        html (``str``, *optional*):
            Content of the rich message to send described using HTML formatting.
            See `rich message formatting options <https://core.telegram.org/bots/api#rich-message-formatting-options>`__ for more details.
            Use *media* field to specify the media used in the message.

        markdown (``str``, *optional*):
            Content of the rich message to send described using Markdown formatting.
            See `rich message formatting options <https://core.telegram.org/bots/api#rich-message-formatting-options>`__ for more details.
            Use *media* field to specify the media used in the message.

        media (List of :obj:`~pyrogram.types.InputRichMessageMedia`, *optional*):
            List of media that are specified in the *markdown* or *html* fields using
            ``tg://photo?id=``, ``tg://video?id=``, ``tg://document?id=``, and ``tg://audio?id=`` links.

        is_rtl (``bool``, *optional*):
            Pass *True* if the rich message must be shown right-to-left.

        skip_entity_detection (``bool``, *optional*):
            Pass *True* to skip automatic detection of entities
            (e.g., URLs, email addresses, username mentions, hashtags, cashtags, bot commands, or phone numbers) in the text.
    """

    def __init__(
        self,
        blocks: list[types.InputRichBlock] | None = None,
        html: str | None = None,
        markdown: str | None = None,
        media: list[types.InputRichMessageMedia] | None = None,
        is_rtl: bool | None = None,
        skip_entity_detection: bool | None = None,
    ) -> None:
        super().__init__()

        self.blocks = blocks
        self.html = html
        self.markdown = markdown
        self.media = media
        self.is_rtl = is_rtl
        self.skip_entity_detection = skip_entity_detection
        self._received: raw.types.RichMessage | None = None

    @staticmethod
    def _from_received(rich_message: types.RichMessage) -> InputRichMessage:
        """Build the input that sends a received rich message again."""
        if rich_message.raw is None:
            msg = "Only a rich message received from Telegram can be sent again"
            raise ValueError(msg)

        # A partial message carries only its first blocks, so sending it would drop the rest.
        if rich_message.is_partial:
            msg = "A partial rich message cannot be sent again"
            raise ValueError(msg)

        input_rich_message = InputRichMessage(is_rtl=rich_message.is_rtl)
        input_rich_message._received = rich_message.raw

        return input_rich_message

    async def write(
        self,
        *,
        client: pyrogram.Client,
        chat_id: int | str | None = None,
    ) -> raw.base.InputRichMessage:
        if self._received is not None:
            return await self._write_received(
                received=self._received,
                client=client,
            )

        if self.blocks:
            return await self._write_blocks(
                blocks=self.blocks,
                client=client,
                chat_id=chat_id,
            )

        files: list[raw.base.InputRichFile] | None = None
        if self.media:
            files = [
                await item.write(
                    client=client,
                    chat_id=chat_id,
                )
                for item in self.media
            ]

        if self.html:
            return raw.types.InputRichMessageHTML(
                html=self.html,
                rtl=self.is_rtl,
                noautolink=self.skip_entity_detection,
                files=files,
            )

        if self.markdown:
            return raw.types.InputRichMessageMarkdown(
                markdown=self.markdown,
                rtl=self.is_rtl,
                noautolink=self.skip_entity_detection,
                files=files,
            )

        raise ValueError("You must provide either blocks, markdown or html in the rich message")

    async def _write_blocks(
        self,
        *,
        blocks: list[types.InputRichBlock],
        client: pyrogram.Client,
        chat_id: int | str | None,
    ) -> raw.types.InputRichMessage:
        photos: list[raw.base.InputPhoto] = []
        documents: list[raw.base.InputDocument] = []

        raw_blocks = [
            await block.write(
                client=client,
                chat_id=chat_id,
                photos=photos,
                documents=documents,
            )
            for block in blocks
        ]

        return raw.types.InputRichMessage(
            rtl=self.is_rtl,
            noautolink=self.skip_entity_detection,
            blocks=raw_blocks,
            photos=photos or None,
            documents=documents or None,
            users=await self._resolve_mentioned_users(
                blocks=raw_blocks,
                client=client,
            ),
        )

    async def _write_received(
        self,
        *,
        received: raw.types.RichMessage,
        client: pyrogram.Client,
    ) -> raw.types.InputRichMessage:
        return raw.types.InputRichMessage(
            rtl=self.is_rtl,
            blocks=received.blocks,
            photos=[
                raw.types.InputPhoto(
                    id=photo.id,
                    access_hash=photo.access_hash,
                    file_reference=photo.file_reference,
                )
                for photo in received.photos
            ]
            or None,
            documents=[
                raw.types.InputDocument(
                    id=document.id,
                    access_hash=document.access_hash,
                    file_reference=document.file_reference,
                )
                for document in received.documents
            ]
            or None,
            users=await self._resolve_mentioned_users(
                blocks=received.blocks,
                client=client,
            ),
        )

    @staticmethod
    async def _resolve_mentioned_users(
        *,
        blocks: list[raw.base.PageBlock],
        client: pyrogram.Client,
    ) -> list[raw.base.InputUser] | None:
        users: list[raw.base.InputUser] = []
        for user_id in _collect_mentioned_user_ids(blocks):
            peer = await client.resolve_peer(user_id)
            users.append(
                raw.types.InputUser(
                    user_id=peer.user_id,
                    access_hash=peer.access_hash,
                ),
            )

        return users or None
