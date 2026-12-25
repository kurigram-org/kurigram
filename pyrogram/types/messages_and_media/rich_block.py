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

from typing import Literal

import pyrogram
from pyrogram import raw, types

from ..object import Object


def _get_ordered_list_label(num: int, list_type: Literal["a", "A", "i", "I", "1"]) -> str:
    if list_type in ("a", "A") and num > 0:
        result = ""
        temp_num = num

        while temp_num > 0:
            temp_num -= 1
            result = chr(ord("A" if list_type == "A" else "a") + temp_num % 26) + result
            temp_num //= 26

        return result + "."

    if list_type in ("i", "I") and num > 0 and num < 4000:
        val = [
            (1000, "M"),
            (900, "CM"),
            (500, "D"),
            (400, "CD"),
            (100, "C"),
            (90, "XC"),
            (50, "L"),
            (40, "XL"),
            (10, "X"),
            (9, "IX"),
            (5, "V"),
            (4, "IV"),
            (1, "I"),
        ]

        result = ""

        for value, numeral in val:
            count = int(num / value)
            result += numeral * count
            num -= value * count

        if list_type == "i":
            result = result.lower()

        return result + "."

    return f"{num}."


class RichBlock(Object):
    """This object represents a block in a rich formatted message.

    It can be one of:

    - :obj:`~pyrogram.types.RichBlockCaption`
    - :obj:`~pyrogram.types.RichBlockTableCell`
    - :obj:`~pyrogram.types.RichBlockListItem`
    - :obj:`~pyrogram.types.RichBlockParagraph`
    - :obj:`~pyrogram.types.RichBlockSectionHeading`
    - :obj:`~pyrogram.types.RichBlockPreformatted`
    - :obj:`~pyrogram.types.RichBlockFooter`
    - :obj:`~pyrogram.types.RichBlockDivider`
    - :obj:`~pyrogram.types.RichBlockMathematicalExpression`
    - :obj:`~pyrogram.types.RichBlockAnchor`
    - :obj:`~pyrogram.types.RichBlockList`
    - :obj:`~pyrogram.types.RichBlockBlockQuotation`
    - :obj:`~pyrogram.types.RichBlockExpandableBlockQuotation`
    - :obj:`~pyrogram.types.RichBlockPullQuotation`
    - :obj:`~pyrogram.types.RichBlockCollage`
    - :obj:`~pyrogram.types.RichBlockSlideshow`
    - :obj:`~pyrogram.types.RichBlockTable`
    - :obj:`~pyrogram.types.RichBlockDetails`
    - :obj:`~pyrogram.types.RichBlockMap`
    - :obj:`~pyrogram.types.RichBlockButtons`
    - :obj:`~pyrogram.types.RichBlockAnimation`
    - :obj:`~pyrogram.types.RichBlockAudio`
    - :obj:`~pyrogram.types.RichBlockDocument`
    - :obj:`~pyrogram.types.RichBlockPhoto`
    - :obj:`~pyrogram.types.RichBlockVideo`
    - :obj:`~pyrogram.types.RichBlockVoiceNote`
    - :obj:`~pyrogram.types.RichBlockThinking`
    - :obj:`~pyrogram.types.RichBlockUnsupported`
    """

    def __init__(self):
        super().__init__()

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        rich_block: raw.base.PageBlock,
        photos: dict[int, raw.base.Photo] | None = None,
        documents: dict[int, raw.base.Document] | None = None,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichBlock:
        photos = photos or {}
        documents = documents or {}
        users = users or {}
        chats = chats or {}

        if isinstance(rich_block, raw.types.PageBlockParagraph):
            return RichBlockParagraph(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
            )
        if isinstance(rich_block, raw.types.PageBlockHeading1):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=1,
            )
        if isinstance(rich_block, raw.types.PageBlockHeading2):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=2,
            )
        if isinstance(rich_block, raw.types.PageBlockHeading3):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=3,
            )
        if isinstance(rich_block, raw.types.PageBlockHeading4):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=4,
            )
        if isinstance(rich_block, raw.types.PageBlockHeading5):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=5,
            )
        if isinstance(rich_block, raw.types.PageBlockHeading6):
            return RichBlockSectionHeading(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                size=6,
            )
        if isinstance(rich_block, raw.types.PageBlockPreformatted):
            return RichBlockPreformatted(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                language=rich_block.language,
            )
        if isinstance(rich_block, raw.types.PageBlockFooter):
            return RichBlockFooter(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
            )
        if isinstance(rich_block, raw.types.PageBlockDivider):
            return RichBlockDivider()
        if isinstance(rich_block, raw.types.PageBlockMath):
            return RichBlockMathematicalExpression(expression=rich_block.source)
        if isinstance(rich_block, raw.types.PageBlockAnchor):
            return RichBlockAnchor(name=rich_block.name)
        if isinstance(rich_block, raw.types.PageBlockList):
            return RichBlockList(
                items=types.List(
                    [
                        await types.RichBlockListItem._parse_list_item(
                            client, list_item, photos, documents, users, chats
                        )
                        for list_item in rich_block.items
                    ]
                )
            )
        if isinstance(rich_block, raw.types.PageBlockOrderedList):
            return RichBlockList(
                items=types.List(
                    [
                        await types.RichBlockListItem._parse_list_item(
                            client, list_item, photos, documents, users, chats
                        )
                        for list_item in rich_block.items
                    ]
                )
            )
        if isinstance(rich_block, raw.types.PageBlockBlockquoteBlocks):
            return RichBlockBlockQuotation(
                blocks=types.List(
                    [
                        await types.RichBlock._parse(
                            client, nested_block, photos, documents, users, chats
                        )
                        for nested_block in rich_block.blocks
                    ]
                ),
                credit=await types.RichText._parse(client, rich_block.caption, users, chats),
            )
        if isinstance(rich_block, raw.types.PageBlockBlockquote):
            if rich_block.collapsed:
                return RichBlockExpandableBlockQuotation(
                    text=await types.RichText._parse(client, rich_block.text, users, chats),
                    credit=await types.RichText._parse(client, rich_block.caption, users, chats),
                )

            return RichBlockBlockQuotation(
                blocks=types.List(
                    [
                        RichBlockParagraph(
                            text=await types.RichText._parse(client, rich_block.text, users, chats)
                        )
                    ]
                ),
                credit=await types.RichText._parse(client, rich_block.caption, users, chats),
            )
        if isinstance(rich_block, raw.types.PageBlockPullquote):
            return RichBlockPullQuotation(
                text=await types.RichText._parse(client, rich_block.text, users, chats),
                credit=await types.RichText._parse(client, rich_block.caption, users, chats),
            )
        if isinstance(rich_block, raw.types.PageBlockCollage):
            return RichBlockCollage(
                blocks=types.List(
                    [
                        await types.RichBlock._parse(
                            client, nested_block, photos, documents, users, chats
                        )
                        for nested_block in rich_block.items
                    ]
                ),
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockSlideshow):
            return RichBlockSlideshow(
                blocks=types.List(
                    [
                        await types.RichBlock._parse(
                            client, nested_block, photos, documents, users, chats
                        )
                        for nested_block in rich_block.items
                    ]
                ),
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockTable):
            return await RichBlockTable._parse_table(client, rich_block, users, chats)

        if isinstance(rich_block, raw.types.PageBlockDetails):
            return RichBlockDetails(
                summary=await types.RichText._parse(client, rich_block.title, users, chats),
                blocks=types.List(
                    [
                        await types.RichBlock._parse(
                            client, nested_block, photos, documents, users, chats
                        )
                        for nested_block in rich_block.blocks
                    ]
                ),
                is_open=rich_block.open,
            )
        if isinstance(rich_block, raw.types.PageBlockMap):
            return RichBlockMap(
                location=types.Location._parse(rich_block.geo)
                if isinstance(rich_block.geo, raw.types.GeoPoint)
                else None,
                zoom=rich_block.zoom,
                width=rich_block.w,
                height=rich_block.h,
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockButtonRow):
            align = None

            if rich_block.align_left:
                align = "left"
            elif rich_block.align_center:
                align = "center"
            elif rich_block.align_right:
                align = "right"

            return RichBlockButtons(
                buttons=types.List(
                    [
                        await types.RichMessageButton._parse(client, button)
                        for button in rich_block.buttons
                    ]
                ),
                align=align,
            )
        if isinstance(rich_block, raw.types.PageBlockVideo):
            doc = documents.get(rich_block.video_id)

            if not isinstance(doc, raw.types.Document):
                return RichBlockUnsupported(
                    original_type=type(rich_block).__name__,
                    raw=rich_block,
                )

            attributes = {type(i): i for i in doc.attributes}

            file_name = getattr(
                attributes.get(raw.types.DocumentAttributeFilename, None), "file_name", None
            )

            if raw.types.DocumentAttributeAnimated in attributes:
                video_attributes = attributes.get(raw.types.DocumentAttributeVideo, None)

                return RichBlockAnimation(
                    animation=types.Animation._parse(client, doc, video_attributes, file_name),
                    has_spoiler=rich_block.spoiler,
                    caption=await types.RichBlockCaption._parse_caption(
                        client,
                        rich_block.caption,
                        users,
                        chats,
                    ),
                )
            elif raw.types.DocumentAttributeVideo in attributes:
                video_attributes = attributes[raw.types.DocumentAttributeVideo]

                return RichBlockVideo(
                    video=types.Video._parse(client, doc, video_attributes, file_name),
                    has_spoiler=rich_block.spoiler,
                    caption=await types.RichBlockCaption._parse_caption(
                        client,
                        rich_block.caption,
                        users,
                        chats,
                    ),
                )
            elif raw.types.DocumentAttributeAudio in attributes:
                audio_attributes = attributes[raw.types.DocumentAttributeAudio]

                if audio_attributes.voice:
                    return RichBlockVoiceNote(
                        voice_note=types.Voice._parse(client, doc, audio_attributes),
                        caption=await types.RichBlockCaption._parse_caption(
                            client,
                            rich_block.caption,
                            users,
                            chats,
                        ),
                    )
                else:
                    return RichBlockAudio(
                        audio=types.Audio._parse(client, doc, audio_attributes, file_name),
                        caption=await types.RichBlockCaption._parse_caption(
                            client,
                            rich_block.caption,
                            users,
                            chats,
                        ),
                    )
        if isinstance(rich_block, raw.types.PageBlockDocument):
            doc = documents.get(rich_block.document_id)

            if not isinstance(doc, raw.types.Document):
                return RichBlockUnsupported(
                    original_type=type(rich_block).__name__,
                    raw=rich_block,
                )

            attributes = {type(i): i for i in doc.attributes}

            file_name = getattr(
                attributes.get(raw.types.DocumentAttributeFilename, None), "file_name", None
            )

            return RichBlockDocument(
                document=types.Document._parse(client, doc, file_name),
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockAudio):
            doc = documents.get(rich_block.audio_id)

            if not isinstance(doc, raw.types.Document):
                return RichBlockUnsupported(
                    original_type=type(rich_block).__name__,
                    raw=rich_block,
                )

            attributes = {type(i): i for i in doc.attributes}

            file_name = getattr(
                attributes.get(raw.types.DocumentAttributeFilename, None), "file_name", None
            )

            audio_attributes = attributes[raw.types.DocumentAttributeAudio]

            if audio_attributes.voice:
                return RichBlockVoiceNote(
                    voice_note=types.Voice._parse(client, doc, audio_attributes),
                    caption=await types.RichBlockCaption._parse_caption(
                        client,
                        rich_block.caption,
                        users,
                        chats,
                    ),
                )

            return RichBlockAudio(
                audio=types.Audio._parse(client, doc, audio_attributes, file_name),
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockPhoto):
            photo = photos.get(rich_block.photo_id)

            if not isinstance(photo, raw.types.Photo):
                return RichBlockUnsupported(
                    original_type=type(rich_block).__name__,
                    raw=rich_block,
                )

            return RichBlockPhoto(
                photo=types.Photo._parse(client, photo),
                has_spoiler=rich_block.spoiler,
                caption=await types.RichBlockCaption._parse_caption(
                    client,
                    rich_block.caption,
                    users,
                    chats,
                ),
            )
        if isinstance(rich_block, raw.types.PageBlockThinking):
            return RichBlockThinking(
                text=await types.RichText._parse(client, rich_block.text, users, chats)
            )

        # if isinstance(rich_block, raw.types.PageBlockAuthorDate):
        # if isinstance(rich_block, raw.types.PageBlockChannel):
        # if isinstance(rich_block, raw.types.PageBlockCover):
        # if isinstance(rich_block, raw.types.PageBlockEmbed):
        # if isinstance(rich_block, raw.types.PageBlockEmbedPost):
        # if isinstance(rich_block, raw.types.PageBlockHeader):
        # if isinstance(rich_block, raw.types.PageBlockKicker):
        # if isinstance(rich_block, raw.types.PageBlockRelatedArticles):
        # if isinstance(rich_block, raw.types.PageBlockSubheader):
        # if isinstance(rich_block, raw.types.PageBlockSubtitle):
        # if isinstance(rich_block, raw.types.PageBlockTitle):
        # if isinstance(rich_block, raw.types.PageBlockUnsupported):

        return RichBlockUnsupported(
            original_type=type(rich_block).__name__,
            raw=rich_block,
        )


class RichBlockUnsupported(RichBlock):
    """An unsupported rich block, identified by its original raw constructor name.

    Parameters:
        original_type (``str``, *optional*):
            Name of the raw constructor the library cannot represent, such as ``PageBlockEmbed``.

        raw (:obj:`~pyrogram.raw.base.PageBlock`, *optional*):
            The raw object as received from the server.
    """

    def __init__(
        self,
        *,
        original_type: str | None = None,
        raw: raw.base.PageBlock | None = None,
    ) -> None:
        super().__init__()

        self.original_type = original_type
        self.raw = raw


class RichBlockCaption(RichBlock):
    """Caption of a rich formatted block.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Block caption.

        credit (:obj:`~pyrogram.types.RichText`, *optional*):
            Block credit which corresponds to the HTML tag <cite>.
    """

    def __init__(
        self,
        text: types.RichText,
        credit: types.RichText | None = None,
    ):
        super().__init__()

        self.text = text
        self.credit = credit

    @staticmethod
    async def _parse_caption(
        client: pyrogram.Client,
        caption: raw.types.PageCaption,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichBlockCaption:
        return RichBlockCaption(
            text=await types.RichText._parse(client, caption.text, users, chats),
            credit=await types.RichText._parse(client, caption.credit, users, chats),
        )

    async def write(self, client: pyrogram.Client) -> raw.types.PageCaption:
        return raw.types.PageCaption(
            text=await types.RichText._write(client, self.text),
            credit=await types.RichText._write(client, self.credit),
        )


class RichBlockTableCell(RichBlock):
    """Cell in a table.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`, *optional*):
            Text in the cell.
            If omitted, then the cell is invisible.

        is_header (``bool``, *optional*):
            True, if the cell is a header cell.

        colspan (``int``, *optional*):
            The number of columns the cell spans if it is bigger than 1.

        rowspan (``int``, *optional*):
            The number of rows the cell spans if it is bigger than 1.

        align (``str``, *optional*):
            Horizontal cell content alignment.
            Currently, must be one of "left", "center", or "right".

        valign (``str``, *optional*):
            Vertical cell content alignment.
            Currently, must be one of "top", "middle", or "bottom".
    """

    def __init__(
        self,
        text: types.RichText | None = None,
        is_header: bool | None = None,
        colspan: int | None = None,
        rowspan: int | None = None,
        align: str | None = None,
        valign: str | None = None,
    ):
        super().__init__()

        self.text = text
        self.is_header = is_header
        self.colspan = colspan
        self.rowspan = rowspan
        self.align = align
        self.valign = valign

    @staticmethod
    async def _parse_table_cell(
        client: pyrogram.Client,
        table_cell: raw.base.PageTableCell,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichBlockTableCell:
        align = "left"
        if table_cell.align_center:
            align = "center"
        elif table_cell.align_right:
            align = "right"

        valign = "top"
        if table_cell.valign_middle:
            valign = "middle"
        elif table_cell.valign_bottom:
            valign = "bottom"

        return RichBlockTableCell(
            text=await types.RichText._parse(client, table_cell.text, users, chats),
            is_header=table_cell.header,
            colspan=max(table_cell.colspan or 1, 1),
            rowspan=max(table_cell.rowspan or 1, 1),
            align=align,
            valign=valign,
        )

    async def write(self, client: pyrogram.Client) -> raw.types.PageTableCell:
        text = await types.RichText._write(client, self.text) if self.text is not None else None

        return raw.types.PageTableCell(
            header=self.is_header,
            align_center=self.align == "center",
            align_right=self.align == "right",
            valign_middle=self.valign == "middle",
            valign_bottom=self.valign == "bottom",
            text=text,
            colspan=self.colspan,
            rowspan=self.rowspan,
        )


class RichBlockListItem(RichBlock):
    """An item of a list.

    Parameters:
        label (``str``):
            Label of the item.

        blocks (List of :obj:`pyrogram.types.RichBlock`):
            The content of the item.

        has_checkbox (``bool``, *optional*):
            True, if the item has a checkbox.

        is_checked (``bool``, *optional*):
            True, if the item has a checked checkbox.

        value (``int``, *optional*):
            For ordered lists, the numeric value of the item label.

        type (``str``, *optional*):
            For ordered lists, the type of the item label.
            Must be one of "a" for lowercase letters, "A" for uppercase letters,
            "i" for lowercase Roman numerals, "I" for uppercase Roman numerals,
            or "1" for decimal numbers.
    """

    def __init__(
        self,
        label: str,
        blocks: list[types.RichBlock],
        has_checkbox: bool | None = None,
        is_checked: bool | None = None,
        value: int | None = None,
        type: str | None = None,
    ):
        super().__init__()

        self.label = label
        self.blocks = blocks
        self.has_checkbox = has_checkbox
        self.is_checked = is_checked
        self.value = value
        self.type = type

    @staticmethod
    async def _parse_list_item(
        client: pyrogram.Client,
        list_item: raw.base.PageListItem | raw.base.PageListOrderedItem,
        photos: dict[int, raw.base.Photo] | None = None,
        documents: dict[int, raw.base.Document] | None = None,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichBlockListItem | RichBlockUnsupported:
        if isinstance(list_item, raw.types.PageListItemBlocks):
            blocks = types.List(
                [
                    await types.RichBlock._parse(client, block, photos, documents, users, chats)
                    for block in list_item.blocks
                ]
            )
            label = "•"
            has_checkbox = list_item.checkbox
            is_checked = list_item.checked
            value = None
            item_type = None

        elif isinstance(list_item, raw.types.PageListItemText):
            blocks = types.List(
                [
                    types.RichBlockParagraph(
                        text=await types.RichText._parse(client, list_item.text, users, chats)
                    )
                ]
            )
            label = "•"
            has_checkbox = list_item.checkbox
            is_checked = list_item.checked
            value = None
            item_type = None

        elif isinstance(list_item, raw.types.PageListOrderedItemBlocks):
            blocks = types.List(
                [
                    await types.RichBlock._parse(client, block, photos, documents, users, chats)
                    for block in list_item.blocks
                ]
            )
            has_checkbox = list_item.checkbox
            is_checked = list_item.checked
            value = list_item.value
            item_type = list_item.type or "1"

            if value is not None:
                label = _get_ordered_list_label(value, item_type)
            else:
                label = list_item.num

        elif isinstance(list_item, raw.types.PageListOrderedItemText):
            blocks = types.List(
                [
                    types.RichBlockParagraph(
                        text=await types.RichText._parse(client, list_item.text, users, chats)
                    )
                ]
            )
            has_checkbox = list_item.checkbox
            is_checked = list_item.checked
            value = list_item.value
            item_type = list_item.type or "1"

            if value is not None:
                label = _get_ordered_list_label(value, item_type)
            else:
                label = list_item.num
        else:
            return RichBlockUnsupported(original_type=type(list_item).__name__)

        return RichBlockListItem(
            label=label,
            blocks=blocks,
            has_checkbox=has_checkbox,
            is_checked=is_checked,
            value=value,
            type=item_type,
        )


class RichBlockParagraph(RichBlock):
    """A text paragraph, corresponding to the HTML tag ``<p>``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.
    """

    def __init__(
        self,
        text: types.RichText,
    ):
        super().__init__()

        self.text = text


class RichBlockSectionHeading(RichBlock):
    """A section heading, corresponding to the HTML tags ``<h1>``, ``<h2>``, ``<h3>``, ``<h4>``, ``<h5>``, or ``<h6>``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.

        size (``int``):
            Relative size of the text font, 1-6.
            1 is the largest, 6 is the smallest.
    """

    def __init__(
        self,
        text: types.RichText,
        size: int,
    ):
        super().__init__()

        self.text = text
        self.size = size


class RichBlockPreformatted(RichBlock):
    """A preformatted text block, corresponding to the nested HTML tags ``<pre>`` and ``<code>``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.

        language (``str``, *optional*):
            The programming language of the text.
    """

    def __init__(
        self,
        text: types.RichText,
        language: str | None = None,
    ):
        super().__init__()

        self.text = text
        self.language = language


class RichBlockFooter(RichBlock):
    """A footer, corresponding to the HTML tag ``<footer>``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.
    """

    def __init__(self, text: types.RichText):
        super().__init__()

        self.text = text


class RichBlockDivider(RichBlock):
    """A divider, corresponding to the HTML tag ``<hr/>``."""

    def __init__(self):
        super().__init__()


class RichBlockMathematicalExpression(RichBlock):
    """A block with a mathematical expression in LaTeX format, corresponding to the custom HTML tag ``<tg-math-block>``.

    Parameters:
        expression (``str``):
            The mathematical expression in LaTeX format.
    """

    def __init__(self, expression: str):
        super().__init__()

        self.expression = expression


class RichBlockAnchor(RichBlock):
    """A block with an anchor, corresponding to the HTML tag ``<a>`` with the attribute ``name``.

    Parameters:
        name (``str``):
            The name of the anchor.
    """

    def __init__(self, name: str):
        super().__init__()

        self.name = name


class RichBlockList(RichBlock):
    """A list of blocks, corresponding to the HTML tag ``<ul>`` or ``<ol>`` with multiple nested tags ``<li>``.

    Parameters:
        items (List of :obj:`~pyrogram.types.RichBlockListItem` | :obj:`~pyrogram.types.RichBlockUnsupported`):
            Items of the list; an item of a kind the library cannot represent is a
            :obj:`~pyrogram.types.RichBlockUnsupported`.
    """

    def __init__(self, items: list[types.RichBlockListItem | types.RichBlockUnsupported]) -> None:
        super().__init__()

        self.items = items


class RichBlockBlockQuotation(RichBlock):
    """A block quotation, corresponding to the HTML tag ``<blockquote>``.

    Parameters:
        blocks (List of :obj:`pyrogram.types.RichBlock`):
            Content of the block.

        credit (:obj:`~pyrogram.types.RichText`, *optional*):
            Credit of the block.
    """

    def __init__(self, blocks: list[types.RichBlock], credit: types.RichText | None = None):
        super().__init__()

        self.blocks = blocks
        self.credit = credit


class RichBlockExpandableBlockQuotation(RichBlock):
    """A block quotation, corresponding to the HTML tag ``<blockquote>`` with custom attribute ``"expandable"``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Content of the block.

        credit (:obj:`~pyrogram.types.RichText`, *optional*):
            Credit of the block.
    """

    def __init__(self, text: types.RichText, credit: types.RichText | None = None):
        super().__init__()

        self.text = text
        self.credit = credit


class RichBlockPullQuotation(RichBlock):
    """A quotation with centered text, loosely corresponding to the HTML tag ``<aside>``.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.

        credit (:obj:`~pyrogram.types.RichText`, *optional*):
            Credit of the block.
    """

    def __init__(self, text: types.RichText, credit: types.RichText | None = None):
        super().__init__()

        self.text = text
        self.credit = credit


class RichBlockCollage(RichBlock):
    """A collage, corresponding to the custom HTML tag ``<tg-collage>``.

    Parameters:
        blocks (List of :obj:`~pyrogram.types.RichBlock`):
            Elements of the collage.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self, blocks: list[types.RichBlock], caption: types.RichBlockCaption | None = None
    ):
        super().__init__()

        self.blocks = blocks
        self.caption = caption


class RichBlockSlideshow(RichBlock):
    """A slideshow, corresponding to the custom HTML tag ``<tg-slideshow>``.

    Parameters:
        blocks (List of :obj:`~pyrogram.types.RichBlock`):
            Elements of the slideshow.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self, blocks: list[types.RichBlock], caption: types.RichBlockCaption | None = None
    ):
        super().__init__()

        self.blocks = blocks
        self.caption = caption


class RichBlockTable(RichBlock):
    """A table, corresponding to the HTML tag ``<table>``.

    Parameters:
        cells (List of List of :obj:`~pyrogram.types.RichBlockTableCell`):
            Cells of the table.

        is_bordered (``bool``, *optional*):
            True, if the table has borders.

        is_striped (``bool``, *optional*):
            True, if the table is striped.

        is_compact (``bool``, *optional*):
            True, if the table is compact.

        caption (:obj:`~pyrogram.types.RichText`, *optional*):
            Caption of the table.
    """

    def __init__(
        self,
        cells: list[list[types.RichBlockTableCell]],
        is_bordered: bool | None = None,
        is_striped: bool | None = None,
        is_compact: bool | None = None,
        caption: types.RichText | None = None,
    ):
        super().__init__()

        self.cells = cells
        self.is_bordered = is_bordered
        self.is_striped = is_striped
        self.is_compact = is_compact
        self.caption = caption

    @staticmethod
    async def _parse_table(
        client: pyrogram.Client,
        page_block: raw.types.PageBlockTable,
        users: dict[int, raw.base.User] | None = None,
        chats: dict[int, raw.base.Chat] | None = None,
    ) -> RichBlockTable:
        cells = []

        if page_block.rows:
            for row in page_block.rows:
                row_cells = []
                if row.cells:
                    for table_cell in row.cells:
                        cell = await RichBlockTableCell._parse_table_cell(
                            client,
                            table_cell,
                            users,
                            chats,
                        )
                        row_cells.append(cell)

                if row_cells:
                    cells.append(row_cells)

        return RichBlockTable(
            cells=cells,
            is_bordered=page_block.bordered,
            is_striped=page_block.striped,
            is_compact=page_block.compact,
            caption=await types.RichText._parse(client, page_block.title, users, chats),
        )


class RichBlockDetails(RichBlock):
    """An expandable block for details disclosure, corresponding to the HTML tag ``<details>``.

    Parameters:
        summary (:obj:`~pyrogram.types.RichText`):
            Always shown summary of the block.

        blocks (List of :obj:`~pyrogram.types.RichBlock`):
            Content of the block.

        is_open (``bool``, *optional*):
            True, if the content of the block is visible by default.
    """

    def __init__(
        self,
        summary: types.RichText,
        blocks: list[types.RichBlock],
        is_open: bool | None = None,
    ):
        super().__init__()

        self.summary = summary
        self.blocks = blocks
        self.is_open = is_open


class RichBlockMap(RichBlock):
    """A block with a map, corresponding to the custom HTML tag ``<tg-map>``.

    Parameters:
        location (:obj:`~pyrogram.types.Location`, *optional*):
            Location of the center of the map.
            ``None`` when the server sent the map without a location.

        zoom (``int``):
            Map zoom level.

        width (``int``):
            Expected width of the map.

        height (``int``):
            Expected height of the map.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self,
        location: types.Location | None,
        zoom: int,
        width: int,
        height: int,
        caption: types.RichBlockCaption | None = None,
    ):
        super().__init__()

        self.location = location
        self.zoom = zoom
        self.width = width
        self.height = height
        self.caption = caption


class RichBlockButtons(RichBlock):
    """A block containing a list of buttons that are shown in one row, corresponding to the custom HTML tag ``<tg-button-row>``.

    Parameters:
        buttons (List of :obj:`~pyrogram.types.RichMessageButton`):
            The buttons.

        align (``str``, *optional*):
            Horizontal alignment of the buttons.
            Currently, must be one of "left", "center", or "right".
    """

    def __init__(
        self,
        buttons: list[types.RichMessageButton],
        align: str | None = None,
    ):
        super().__init__()

        self.buttons = buttons
        self.align = align


class RichBlockAnimation(RichBlock):
    """A block with an animation, corresponding to the HTML tag ``<video>``.

    Parameters:
        animation (:obj:`~pyrogram.types.Animation`):
            The animation.

        has_spoiler (``bool``, *optional*):
            True, if the media preview is covered by a spoiler animation.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self,
        animation: types.Animation,
        has_spoiler: bool | None = None,
        caption: types.RichBlockCaption | None = None,
    ):
        super().__init__()

        self.animation = animation
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockAudio(RichBlock):
    """A block with a music file, corresponding to the HTML tag ``<audio>``.

    Parameters:
        audio (:obj:`~pyrogram.types.Audio`):
            The audio.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(self, audio: types.Audio, caption: types.RichBlockCaption | None = None):
        super().__init__()

        self.audio = audio
        self.caption = caption


class RichBlockDocument(RichBlock):
    """A block with a general file, corresponding to the custom HTML tag ``<tg-document>``.

    Parameters:
        document (:obj:`~pyrogram.types.Document`):
            The document.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self,
        document: types.Document,
        caption: types.RichBlockCaption | None = None,
    ):
        super().__init__()

        self.document = document
        self.caption = caption


class RichBlockPhoto(RichBlock):
    """A block with a photo, corresponding to the HTML tag ``<photo>``.

    Parameters:
        photo (:obj:`~pyrogram.types.Photo`):
            The photo.

        has_spoiler (``bool``, *optional*):
            True, if the media preview is covered by a spoiler animation.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self,
        photo: types.Photo,
        has_spoiler: bool | None = None,
        caption: types.RichBlockCaption | None = None,
    ):
        super().__init__()

        self.photo = photo
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockVideo(RichBlock):
    """A block with a video, corresponding to the HTML tag ``<video>``.

    Parameters:
        video (:obj:`~pyrogram.types.Video`):
            The video.

        has_spoiler (``bool``, *optional*):
            True, if the media preview is covered by a spoiler animation.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(
        self,
        video: types.Video,
        has_spoiler: bool | None = None,
        caption: types.RichBlockCaption | None = None,
    ):
        super().__init__()

        self.video = video
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockVoiceNote(RichBlock):
    """A block with a voice note, corresponding to the HTML tag ``<audio>``.

    Parameters:
        voice_note (:obj:`~pyrogram.types.Voice`):
            The voice note.

        caption (:obj:`~pyrogram.types.RichBlockCaption`, *optional*):
            Caption of the block.
    """

    def __init__(self, voice_note: types.Voice, caption: types.RichBlockCaption | None = None):
        super().__init__()

        self.voice_note = voice_note
        self.caption = caption


class RichBlockThinking(RichBlock):
    """A block with a "Thinking..." placeholder, corresponding to the custom HTML tag ``<tg-thinking>``.
    The block may be used only in :meth:`~pyrogram.Client.send_rich_message_draft`, therefore it can't be received in messages.
    See https://t.me/addemoji/AIActions for examples of custom emoji, which are recommended for usage in the block.

    Parameters:
        text (:obj:`~pyrogram.types.RichText`):
            Text of the block.
            See https://t.me/addemoji/AIActions for examples of custom emoji, which are recommended for usage in the block.
    """

    def __init__(
        self,
        text: types.RichText,
    ):
        super().__init__()

        self.text = text
