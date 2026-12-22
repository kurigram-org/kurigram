"""Keep every public rich node represented in both output formats."""

from __future__ import annotations as _annotations

import warnings
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Final

import pytest

from pyrogram import types
from pyrogram.parser.rich_message import UnsupportedRichContentWarning
from pyrogram.types.messages_and_media import rich_block, rich_text

_PARAGRAPH: Final[types.RichBlockParagraph] = types.RichBlockParagraph(text="content")
_CAPTION: Final[types.RichBlockCaption] = types.RichBlockCaption(
    text="caption",
    credit="author",
)

_BUTTON: Final[types.RichMessageButton] = types.RichMessageButton(
    text="button",
    url="https://example.com",
)

_MEDIA: Final[SimpleNamespace] = SimpleNamespace(file_id="file-id")

_BLOCKS: Final[tuple[types.RichBlock, ...]] = (
    _PARAGRAPH,
    types.RichBlockSectionHeading(
        text="heading",
        size=1,
    ),
    types.RichBlockPreformatted(
        text="code",
        language="python",
    ),
    types.RichBlockFooter(text="footer"),
    types.RichBlockDivider(),
    types.RichBlockMathematicalExpression(expression="x+y"),
    types.RichBlockAnchor(name="anchor"),
    types.RichBlockList(
        items=[
            types.RichBlockListItem(
                label="•",
                blocks=[_PARAGRAPH],
            )
        ]
    ),
    types.RichBlockBlockQuotation(
        blocks=[_PARAGRAPH],
        credit="author",
    ),
    types.RichBlockExpandableBlockQuotation(
        text="quote",
        credit="author",
    ),
    types.RichBlockPullQuotation(
        text="quote",
        credit="author",
    ),
    types.RichBlockCollage(
        blocks=[types.RichBlockPhoto(photo=_MEDIA)],
        caption=_CAPTION,
    ),
    types.RichBlockSlideshow(
        blocks=[types.RichBlockPhoto(photo=_MEDIA)],
        caption=_CAPTION,
    ),
    types.RichBlockTable(
        cells=[[types.RichBlockTableCell(text="cell")]],
        caption="caption",
        is_bordered=True,
        is_striped=True,
        is_compact=True,
    ),
    types.RichBlockDetails(
        summary="summary",
        blocks=[_PARAGRAPH],
        is_open=True,
    ),
    types.RichBlockMap(
        location=types.Location(
            latitude=1,
            longitude=2,
        ),
        zoom=3,
        width=100,
        height=100,
        caption=_CAPTION,
    ),
    types.RichBlockButtons(
        buttons=[_BUTTON],
        align="center",
    ),
    types.RichBlockAnimation(
        animation=_MEDIA,
        has_spoiler=True,
        caption=_CAPTION,
    ),
    types.RichBlockAudio(
        audio=_MEDIA,
        caption=_CAPTION,
    ),
    types.RichBlockDocument(
        document=_MEDIA,
        caption=_CAPTION,
    ),
    types.RichBlockPhoto(
        photo=_MEDIA,
        has_spoiler=True,
        caption=_CAPTION,
    ),
    types.RichBlockVideo(
        video=_MEDIA,
        has_spoiler=True,
        caption=_CAPTION,
    ),
    types.RichBlockVoiceNote(
        voice_note=_MEDIA,
        caption=_CAPTION,
    ),
    types.RichBlockThinking(text="thinking"),
)

_TEXTS: Final[tuple[types.RichText, ...]] = (
    types.RichTextBold(text="bold"),
    types.RichTextItalic(text="italic"),
    types.RichTextUnderline(text="underline"),
    types.RichTextStrikethrough(text="strikethrough"),
    types.RichTextSpoiler(text="spoiler"),
    types.RichTextDateTime(
        text="date",
        date=datetime(2026, 1, 1, tzinfo=timezone.utc),
        date_time_format="r",
    ),
    types.RichTextTextMention(
        text="mention",
        user=types.User(id=42),
    ),
    types.RichTextSubscript(text="subscript"),
    types.RichTextSuperscript(text="superscript"),
    types.RichTextMarked(text="marked"),
    types.RichTextCode(text="code"),
    types.RichTextCustomEmoji(
        custom_emoji_id="123",
        alternative_text="🙂",
    ),
    types.RichTextMathematicalExpression(expression="x+y"),
    types.RichTextUrl(
        text="url",
        url="https://example.com",
    ),
    types.RichTextEmailAddress(
        text="email",
        email_address="a@example.com",
    ),
    types.RichTextPhoneNumber(
        text="phone",
        phone_number="+123",
    ),
    types.RichTextBankCardNumber(
        text="card",
        bank_card_number="1234",
    ),
    types.RichTextMention(
        text="@name",
        username="name",
    ),
    types.RichTextHashtag(
        text="#tag",
        hashtag="tag",
    ),
    types.RichTextCashtag(
        text="$USD",
        cashtag="USD",
    ),
    types.RichTextBotCommand(
        text="/start",
        bot_command="start",
    ),
    types.RichTextTonAddress(
        text="EQabc",
        address="EQabc",
    ),
    types.RichTextButton(button=_BUTTON),
    types.RichTextAnchor(
        text="anchor",
        name="a",
    ),
    types.RichTextAnchorLink(
        text="anchor link",
        anchor_name="a",
    ),
    types.RichTextReference(
        text="reference",
        name="r",
    ),
    types.RichTextReferenceLink(
        text="reference link",
        reference_name="r",
    ),
)


def test_every_public_node_has_a_rendering_case() -> None:
    block_classes = {
        value
        for value in vars(rich_block).values()
        if isinstance(value, type) and issubclass(value, types.RichBlock)
    }

    nested_blocks = {types.RichBlockCaption, types.RichBlockTableCell, types.RichBlockListItem}

    assert block_classes - nested_blocks - {types.RichBlock, types.RichBlockUnsupported} == {
        type(node) for node in _BLOCKS
    }

    text_classes = {
        value
        for value in vars(rich_text).values()
        if isinstance(value, type) and issubclass(value, types.RichText)
    }

    assert text_classes - {types.RichText, types.RichTextUnsupported} == {
        type(node) for node in _TEXTS
    }


@pytest.mark.parametrize("format", ["html", "markdown"])
@pytest.mark.parametrize("block", _BLOCKS, ids=lambda node: type(node).__name__)
def test_every_block_renders_without_unsupported_warnings(
    *,
    block: types.RichBlock,
    format: str,
) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", UnsupportedRichContentWarning)
        assert getattr(types.RichMessage(blocks=[block]), format)


@pytest.mark.parametrize("format", ["html", "markdown"])
@pytest.mark.parametrize("text", _TEXTS, ids=lambda node: type(node).__name__)
def test_every_text_renders_without_unsupported_warnings(
    *,
    text: types.RichText,
    format: str,
) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error", UnsupportedRichContentWarning)
        assert getattr(types.RichMessage(blocks=[types.RichBlockParagraph(text=text)]), format)
