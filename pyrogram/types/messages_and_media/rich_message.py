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
from typing import Final

import pyrogram
from pyrogram import raw, types
from pyrogram.raw.core import TLObject

from ..input_content.input_rich_message import _walk
from ..object import Object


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


class RichMessage(Object):
    """Rich formatted message.

    A received rich message can be passed wherever an :obj:`~pyrogram.types.InputRichMessage`
    is taken, such as :meth:`~pyrogram.Client.send_rich_message`, to send it again as it is.

    Parameters:
        blocks (List of :obj:`pyrogram.types.RichBlock`):
            Content of the message.

        is_rtl (``bool``, *optional*):
            True, if the rich message must be shown right-to-left.

        is_partial (``bool``, *optional*):
            True, if the rich message is one part of a larger one.

        raw (:obj:`pyrogram.raw.types.RichMessage`, *optional*):
            The raw object this message was parsed from. Required to send the message again.
    """

    def __init__(
        self,
        *,
        blocks: list[types.RichBlock],
        is_rtl: bool | None = None,
        is_partial: bool | None = None,
        raw: raw.types.RichMessage | None = None,
    ) -> None:
        super().__init__()

        self.blocks = blocks
        self.is_rtl = is_rtl
        self.is_partial = is_partial
        self.raw = raw

    async def write(
        self,
        *,
        client: pyrogram.Client,
        chat_id: int | str | None = None,  # noqa: ARG002 - the signature of `InputRichMessage.write`
    ) -> raw.types.InputRichMessage:
        if self.raw is None:
            msg: str = "Only a rich message received from Telegram can be sent again"
            raise ValueError(msg)

        # Telegram documents no meaning for the `part` flag; the Bot API calls only a
        #  streamed draft partial (https://core.telegram.org/bots/api#sendrichmessagedraft),
        #  so a part is refused rather than sent as if it were whole.
        if self.is_partial:
            msg: str = "A partial rich message cannot be sent again"
            raise ValueError(msg)

        # Read back from bytes rather than `copy.deepcopy`, which takes several frames per
        #  level and hits the recursion limit on nesting the reader still handles.
        received = TLObject.read(BytesIO(self.raw.write()))
        detected = any(isinstance(node, _DETECTED_TEXT) for node in _walk(received.blocks))
        received.blocks[:] = [_input_form(block) for block in received.blocks]

        # Detection runs again only where it ran for the original, so text the sender
        #  kept plain, such as `example.com`, stays plain in the copy.
        return raw.types.InputRichMessage(
            rtl=self.is_rtl,
            noautolink=not detected,
            blocks=received.blocks,
            photos=[
                raw.types.InputPhoto(
                    id=photo.id,
                    access_hash=photo.access_hash,
                    file_reference=photo.file_reference,
                )
                for photo in received.photos
                if isinstance(photo, raw.types.Photo)
            ]
            or None,
            documents=[
                raw.types.InputDocument(
                    id=document.id,
                    access_hash=document.access_hash,
                    file_reference=document.file_reference,
                )
                for document in received.documents
                if isinstance(document, raw.types.Document)
            ]
            or None,
            users=await types.InputRichMessage._resolve_mentioned_users(
                blocks=received.blocks,
                client=client,
            ),
        )

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        rich_message: raw.types.RichMessage,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichMessage:
        users = users or {}
        chats = chats or {}

        if isinstance(rich_message, raw.types.RichMessage):
            photos = {photo.id: photo for photo in rich_message.photos}
            documents = {document.id: document for document in rich_message.documents}

            return RichMessage(
                blocks=types.List(
                    [
                        await types.RichBlock._parse(
                            client,
                            block,
                            photos,
                            documents,
                            users,
                            chats,
                        )
                        for block in rich_message.blocks
                    ]
                ),
                is_rtl=rich_message.rtl,
                is_partial=rich_message.part,
                raw=rich_message,
            )
