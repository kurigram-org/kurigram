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

from io import BytesIO
from typing import TYPE_CHECKING, Final

import pyrogram
from pyrogram import raw, types
from pyrogram.raw.core import TLObject

from ..object import Object

if TYPE_CHECKING:
    from collections.abc import Generator


# Telegram wraps these around text it detected by itself and refuses them in a message
#  sent to it with `400 RICH_MESSAGE_RICH_TEXT_INVALID`, so a copy hands back their text.
_DETECTED_TEXT: Final[tuple[type[TLObject], ...]] = (
    raw.types.TextMention,
    raw.types.TextHashtag,
    raw.types.TextBotCommand,
    raw.types.TextCashtag,
    raw.types.TextAutoUrl,
    raw.types.TextAutoEmail,
    raw.types.TextAutoPhone,
    raw.types.TextBankCard,
    raw.types.TextTonAddress,
)


def _walk(blocks: list[raw.base.PageBlock]) -> Generator[TLObject]:
    stack: list[TLObject] = list(blocks)

    while stack:
        current = stack.pop()
        yield current

        for slot in current.__slots__:
            value = getattr(current, slot)

            # A received `raw.core.List` is a `TLObject` too, with no slots of its own.
            if isinstance(value, list):
                stack.extend(item for item in value if isinstance(item, TLObject))
            elif isinstance(value, TLObject):
                stack.append(value)


def _collect_mentioned_user_ids(blocks: list[raw.base.PageBlock]) -> list[int]:
    user_ids = (
        node.user_id for node in _walk(blocks) if isinstance(node, raw.types.TextMentionName)
    )

    return list(dict.fromkeys(user_ids))


def _input_geo_point(geo: raw.base.GeoPoint) -> raw.base.InputGeoPoint:
    if isinstance(geo, raw.types.GeoPoint):
        return raw.types.InputGeoPoint(
            lat=geo.lat,
            long=geo.long,
            accuracy_radius=geo.accuracy_radius,
        )

    return raw.types.InputGeoPointEmpty()


def _input_form(value: TLObject) -> TLObject:
    """Rewrite a received object in place into the form Telegram takes in a message sent to it."""
    while isinstance(value, _DETECTED_TEXT):
        value = value.text

    # Telegram refuses a received map with `400 RICH_MESSAGE_BLOCK_INVALID`.
    if isinstance(value, raw.types.PageBlockMap):
        value = raw.types.InputPageBlockMap(
            geo=_input_geo_point(value.geo),
            zoom=value.zoom,
            w=value.w,
            h=value.h,
            caption=value.caption,
        )

    for slot in value.__slots__:
        field = getattr(value, slot)

        if isinstance(field, list):
            field[:] = [_input_form(item) if isinstance(item, TLObject) else item for item in field]
        elif isinstance(field, TLObject):
            setattr(value, slot, _input_form(field))

    return value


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

    async def write(
        self,
        *,
        client: pyrogram.Client,
        chat_id: int | str | None = None,
    ) -> raw.base.InputRichMessage:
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


class _ReceivedRichMessage(InputRichMessage):
    """A rich message received from Telegram, sent again as it is."""

    def __init__(self, rich_message: types.RichMessage) -> None:
        if rich_message.raw is None:
            msg: str = "Only a rich message received from Telegram can be sent again"
            raise ValueError(msg)

        # Telegram documents no meaning for the `part` flag; the Bot API calls only a
        #  streamed draft partial (https://core.telegram.org/bots/api#sendrichmessagedraft),
        #  so a part is refused rather than sent as if it were whole.
        if rich_message.is_partial:
            msg: str = "A partial rich message cannot be sent again"
            raise ValueError(msg)

        # Read back from bytes rather than `copy.deepcopy`, which takes several frames per
        #  level and hits the recursion limit on nesting the reader still handles.
        received = TLObject.read(BytesIO(rich_message.raw.write()))
        detected = any(isinstance(node, _DETECTED_TEXT) for node in _walk(received.blocks))
        received.blocks[:] = [_input_form(block) for block in received.blocks]

        # Detection runs again only where it ran for the original, so text the sender
        #  kept plain, such as `example.com`, stays plain in the copy.
        super().__init__(
            is_rtl=rich_message.is_rtl,
            skip_entity_detection=not detected,
        )

        self._received = received

    async def write(
        self,
        *,
        client: pyrogram.Client,
        chat_id: int | str | None = None,  # noqa: ARG002 - part of the overridden signature
    ) -> raw.types.InputRichMessage:
        return raw.types.InputRichMessage(
            rtl=self.is_rtl,
            noautolink=self.skip_entity_detection,
            blocks=self._received.blocks,
            photos=[
                raw.types.InputPhoto(
                    id=photo.id,
                    access_hash=photo.access_hash,
                    file_reference=photo.file_reference,
                )
                for photo in self._received.photos
                if isinstance(photo, raw.types.Photo)
            ]
            or None,
            documents=[
                raw.types.InputDocument(
                    id=document.id,
                    access_hash=document.access_hash,
                    file_reference=document.file_reference,
                )
                for document in self._received.documents
                if isinstance(document, raw.types.Document)
            ]
            or None,
            users=await self._resolve_mentioned_users(
                blocks=self._received.blocks,
                client=client,
            ),
        )
