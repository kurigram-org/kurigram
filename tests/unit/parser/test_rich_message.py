from __future__ import annotations as _annotations

import asyncio
import warnings
from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from typing import Final

import pytest

from pyrogram import raw, types
from pyrogram.file_id import FileId, FileType
from pyrogram.parser.rich_message import UnsupportedRichContentWarning

_DOCUMENT_ID: Final[str] = (
    "BQACAgIAAx0CAAGgr9AAAgmPX7b4UxbjNoFEO_L0I4s6wrXNJA8AAgQAA4GkuUm9FFvIaOhXWR4E"
)

_PHOTO_ID: Final[str] = (
    "AgACAgIAAx0CAAGgr9AAAgmZX7b7IPLRl8NcV3EJkzHwI1gwT-oAAq2nMRuBpLlJPJY-URZfhTkgfeqKEAADAQADAgADeQAD_54BAAEeBA"
)

_UNSUPPORTED_TEXT: Final[types.RichTextUnsupported] = types.RichTextUnsupported(
    original_type="TextFuture",
    text="x",
)


def _message(blocks: list[types.RichBlock]) -> types.RichMessage:
    return types.RichMessage(blocks=blocks)


def _write(message: types.InputRichMessage) -> raw.base.InputRichMessage:
    async def run() -> raw.base.InputRichMessage:
        return await message.write(client=None)

    return asyncio.run(run())


def test_nested_inline_and_escaping() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(
                text=[
                    types.RichTextBold(text=["bold ", types.RichTextItalic(text="italic")]),
                    " <&> *literal*",
                ]
            )
        ]
    )

    assert rich.html == "<p><b>bold <i>italic</i></b> &lt;&amp;&gt; *literal*</p>"
    assert rich.markdown == "**bold *italic*** &lt;&amp;&gt; \\*literal\\*"


def test_blocks_and_complex_table() -> None:
    rich = _message(
        [
            types.RichBlockSectionHeading(
                text="Title",
                size=2,
            ),
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="A",
                            is_header=True,
                            colspan=2,
                        )
                    ],
                    [
                        types.RichBlockTableCell(text="B"),
                        types.RichBlockTableCell(text="C"),
                    ],
                ],
                is_bordered=True,
            ),
        ],
    )

    assert rich.markdown.startswith("## Title\n\n<table bordered>")
    assert '<th colspan="2">A</th>' in rich.html


def test_simple_table() -> None:
    rich = _message(
        [
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="A",
                            is_header=True,
                        )
                    ],
                    [types.RichBlockTableCell(text="a|b")],
                ]
            )
        ]
    )

    assert rich.markdown == "| A |\n| :--- |\n| a\\|b |"


def test_unknown_block_warns_with_contents_and_skips() -> None:
    class FutureBlock(types.RichBlock):
        def __init__(self) -> None:
            super().__init__()

            self._content: str = "unsupported content"

    rich = _message([FutureBlock(), types.RichBlockParagraph(text="kept")])

    with pytest.warns(UserWarning, match=r"FutureBlock.*blocks\[0\]") as caught:
        assert rich.html == "<p>kept</p>"

    assert "unsupported content" in str(caught[0].message)

    with pytest.warns(UserWarning):
        assert _message([FutureBlock()]).markdown == ""


def test_unknown_inline_preserves_text_and_known_errors_propagate() -> None:
    class FutureText(types.RichText):
        text: str = "kept <text>"

    with pytest.warns(UserWarning, match="FutureText"):
        assert (
            _message([types.RichBlockParagraph(text=FutureText())]).html
            == "<p>kept &lt;text&gt;</p>"
        )

    with pytest.raises(AttributeError):
        _ = _message([types.RichBlockPhoto(photo=None)]).html


def test_embedded_media_and_to_input() -> None:
    rich = types.RichMessage(
        blocks=[types.RichBlockPhoto(photo=SimpleNamespace(file_id="photo-id"))],
        is_rtl=True,
    )

    assert rich.markdown == "![](tg://photo?id=media_1)"
    assert rich.html == '<img src="tg://photo?id=media_1"/>'
    outgoing = rich.to_input(format="markdown")

    assert outgoing.markdown == rich.markdown
    assert outgoing.media == [
        types.InputRichMessageMedia(
            id="media_1",
            media=types.InputMediaPhoto(media="photo-id"),
        ),
    ]

    assert outgoing.is_rtl is True

    with pytest.raises(ValueError):
        rich.to_input(format="invalid")


@pytest.mark.parametrize(
    "content",
    [
        pytest.param({}, id="none"),
        pytest.param({"html": "a", "markdown": "b"}, id="both"),
        pytest.param({"html": ""}, id="empty"),
    ],
)
def test_input_rejects_ambiguous_or_empty_format(*, content: dict[str, str]) -> None:
    with pytest.raises(ValueError):
        _write(types.InputRichMessage(**content))


def test_html_fallback_uses_html_children() -> None:
    rich = _message(
        [
            types.RichBlockDetails(
                summary="Title",
                blocks=[types.RichBlockParagraph(text=types.RichTextBold(text="B"))],
                is_open=True,
            )
        ]
    )

    assert rich.markdown == "<details open><summary>Title</summary><p><b>B</b></p></details>"


def test_code_fences_and_inline_backticks() -> None:
    rich = _message(
        [
            types.RichBlockPreformatted(
                text="```\nhello",
                language="python",
            )
        ]
    )

    assert rich.markdown == "````python\n```\nhello\n````"
    assert (
        _message([types.RichBlockParagraph(text=types.RichTextCode(text="`a`"))]).markdown
        == "`` `a` ``"
    )


@pytest.mark.parametrize(
    ("style_class", "tag"),
    [
        (types.RichTextUnderline, "u"),
        (types.RichTextStrikethrough, "s"),
        (types.RichTextSpoiler, "tg-spoiler"),
        (types.RichTextMarked, "mark"),
        (types.RichTextSubscript, "sub"),
        (types.RichTextSuperscript, "sup"),
    ],
)
def test_inline_styles(
    *,
    style_class: type[
        types.RichTextUnderline
        | types.RichTextStrikethrough
        | types.RichTextSpoiler
        | types.RichTextMarked
        | types.RichTextSubscript
        | types.RichTextSuperscript
    ],
    tag: str,
) -> None:
    rich = _message([types.RichBlockParagraph(text=style_class(text="a&b"))])

    assert rich.html == f"<p><{tag}>a&amp;b</{tag}></p>"
    assert "a&amp;b" in rich.markdown


@pytest.mark.parametrize(
    "node,expected",
    [
        (
            types.RichTextUrl(
                text="link",
                url='https://example.com/?q="&x=1',
            ),
            '<a href="https://example.com/?q=&quot;&amp;x=1">link</a>',
        ),
        (
            types.RichTextEmailAddress(
                text="mail",
                email_address="a@b.com",
            ),
            '<a href="mailto:a@b.com">mail</a>',
        ),
        (
            types.RichTextPhoneNumber(
                text="phone",
                phone_number="+123",
            ),
            '<a href="tel:+123">phone</a>',
        ),
        (
            types.RichTextTextMention(
                text="Ada",
                user=types.User(id=42),
            ),
            '<a href="tg://user?id=42">Ada</a>',
        ),
        (
            types.RichTextAnchor(
                text="",
                name="chapter",
            ),
            '<a name="chapter"></a>',
        ),
        (
            types.RichTextAnchorLink(
                text="go",
                anchor_name="chapter",
            ),
            '<a href="#chapter">go</a>',
        ),
        (
            types.RichTextReference(
                text="note",
                name="n",
            ),
            '<tg-reference name="n">note</tg-reference>',
        ),
        (
            types.RichTextReferenceLink(
                text="go",
                reference_name="n",
            ),
            '<a href="#n">go</a>',
        ),
        (
            types.RichTextCustomEmoji(
                custom_emoji_id="123",
                alternative_text="🙂",
            ),
            '<tg-emoji emoji-id="123">🙂</tg-emoji>',
        ),
        (
            types.RichTextMathematicalExpression(expression="x<y"),
            "<tg-math>x&lt;y</tg-math>",
        ),
    ],
)
def test_rich_inline_html_fallbacks(
    *,
    node: types.RichText,
    expected: str,
) -> None:
    rich = _message([types.RichBlockParagraph(text=node)])

    assert rich.html == "<p>" + expected + "</p>"
    assert rich.markdown == expected


def test_date_time() -> None:

    rich = _message(
        [
            types.RichBlockParagraph(
                text=types.RichTextDateTime(
                    text="today",
                    date=datetime(2026, 1, 1, tzinfo=timezone.utc),
                    date_time_format="D",
                )
            )
        ]
    )

    assert rich.markdown == '<tg-time unix="1767225600" format="D">today</tg-time>'


@pytest.mark.parametrize(
    "node,expected",
    [
        (types.RichBlockFooter(text="end"), "<footer>end</footer>"),
        (types.RichBlockDivider(), "<hr/>"),
        (
            types.RichBlockMathematicalExpression(expression="x<y"),
            "<tg-math-block>x&lt;y</tg-math-block>",
        ),
        (types.RichBlockAnchor(name="here"), '<a name="here"></a>'),
        (types.RichBlockThinking(text="wait"), "<tg-thinking>wait</tg-thinking>"),
        (
            types.RichBlockPullQuotation(
                text="quote",
                credit="author",
            ),
            "<aside>quote<cite>author</cite></aside>",
        ),
        (
            types.RichBlockBlockQuotation(
                blocks=[types.RichBlockParagraph(text="quote")],
                credit="author",
            ),
            "<blockquote><p>quote</p><cite>author</cite></blockquote>",
        ),
    ],
)
def test_remaining_blocks(
    *,
    node: types.RichBlock,
    expected: str,
) -> None:
    assert _message([node]).html == expected


@pytest.mark.parametrize(
    ("block_class", "field", "scheme", "tag"),
    [
        (types.RichBlockPhoto, "photo", "photo", "img"),
        (types.RichBlockVideo, "video", "video", "video"),
        (types.RichBlockAnimation, "animation", "video", "video"),
        (types.RichBlockAudio, "audio", "audio", "audio"),
        (types.RichBlockVoiceNote, "voice_note", "audio", "audio"),
        (types.RichBlockDocument, "document", "document", "tg-document"),
    ],
)
def test_all_media_with_formatted_captions(
    *,
    block_class: type[
        types.RichBlockPhoto
        | types.RichBlockVideo
        | types.RichBlockAnimation
        | types.RichBlockAudio
        | types.RichBlockVoiceNote
        | types.RichBlockDocument
    ],
    field: str,
    scheme: str,
    tag: str,
) -> None:
    block = block_class(
        **{field: SimpleNamespace(file_id="fid")},
        caption=types.RichBlockCaption(
            text=types.RichTextBold(text="caption"),
            credit="author",
        ),
    )

    rich = _message([block])
    media: str = f'<{tag} src="tg://{scheme}?id=media_1"' + ("/>" if tag == "img" else f"></{tag}>")

    assert (
        rich.html
        == f"<figure>{media}<figcaption><b>caption</b><cite>author</cite></figcaption></figure>"
    )

    assert rich.markdown == rich.html


def test_nested_media_dedup_and_edits_are_not_cached() -> None:
    photo = types.RichBlockPhoto(
        photo=SimpleNamespace(file_id="photo-id"),
        has_spoiler=True,
    )

    rich = _message(
        [
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=[photo],
                    )
                ]
            ),
            types.RichBlockCollage(blocks=[photo]),
            types.RichBlockSlideshow(blocks=[photo]),
        ],
    )

    assert rich.markdown.count("tg://photo?id=media_1") == 3
    photo.photo.file_id = "changed"

    assert rich.to_input().media == [
        types.InputRichMessageMedia(
            id="media_1",
            media=types.InputMediaPhoto(media="changed"),
        ),
    ]

    assert "tg-spoiler" in rich.html


def test_unordered_and_ordered_lists() -> None:
    rich = _message(
        [
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=[types.RichBlockParagraph(text="done")],
                        has_checkbox=True,
                        is_checked=True,
                    )
                ]
            )
        ]
    )

    assert rich.markdown == "- [x] done"
    rich.blocks[0].items[0].value = 7
    rich.blocks[0].items[0].type = "i"

    assert '<li value="7" type="i">' in rich.markdown
    assert '<input type="checkbox" checked/>' in rich.html


def test_map_with_caption() -> None:
    rich = _message(
        [
            types.RichBlockMap(
                location=types.Location(
                    latitude=41.9,
                    longitude=12.5,
                ),
                zoom=14,
                width=200,
                height=100,
                caption=types.RichBlockCaption(text="Rome"),
            )
        ]
    )

    assert (
        rich.html
        == '<figure><tg-map lat="41.9" long="12.5" zoom="14"/><figcaption>Rome</figcaption></figure>'
    )


@pytest.mark.parametrize(
    "attribute",
    [
        pytest.param("html", id="html"),
        pytest.param("markdown", id="markdown"),
    ],
)
def test_received_map_without_a_location_warns_and_keeps_its_caption(*, attribute: str) -> None:
    received = raw.types.PageBlockMap(
        geo=raw.types.GeoPointEmpty(),
        zoom=14,
        w=200,
        h=100,
        caption=raw.types.PageCaption(
            text=raw.types.TextPlain(text="Rome"),
            credit=raw.types.TextEmpty(),
        ),
    )

    rich = _message([asyncio.run(types.RichBlock._parse(None, received))])

    with pytest.warns(UnsupportedRichContentWarning, match="RichBlockMap"):
        assert getattr(rich, attribute) == "<p>Rome</p>"


def test_warning_can_be_escalated_and_original_type_retained() -> None:

    rich = _message([types.RichBlockUnsupported(original_type="PageBlockFuture")])

    with warnings.catch_warnings():
        warnings.simplefilter("error", UnsupportedRichContentWarning)

        with pytest.raises(UnsupportedRichContentWarning, match="PageBlockFuture"):
            _ = rich.html


def test_to_input_document_serializes_at_wire_level() -> None:

    rich = types.RichMessage(
        blocks=[types.RichBlockDocument(document=SimpleNamespace(file_id=_DOCUMENT_ID))],
        is_rtl=True,
    )

    outgoing = _write(rich.to_input())
    decoded = raw.core.TLObject.read(BytesIO(outgoing.write()))

    assert decoded.html == '<tg-document src="tg://document?id=media_1"></tg-document>'
    assert decoded.rtl
    assert decoded.files == outgoing.files
    assert decoded.files[0].id == "media_1"


def test_inline_html_in_markdown_protects_literal_markdown() -> None:
    rich = _message([types.RichBlockParagraph(text=types.RichTextUnderline(text="*literal*"))])

    assert rich.markdown == "<u>&#42;literal&#42;</u>"
    assert rich.html == "<p><u>*literal*</u></p>"
    details = _message(
        [
            types.RichBlockDetails(
                summary="*literal*",
                blocks=[],
            )
        ]
    )

    assert "<summary>&#42;literal&#42;</summary>" in details.markdown


def test_adjacent_styles_and_intraword_punctuation_use_html() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(
                text=[types.RichTextBold(text="a"), types.RichTextBold(text="b")]
            )
        ]
    )

    assert rich.markdown == "<b>a</b><b>b</b>"
    rich = _message([types.RichBlockParagraph(text=["a", types.RichTextItalic(text="!"), "b"])])

    assert rich.markdown == "a<i>&#33;</i>b"


@pytest.mark.parametrize("content", ["", " ", "   "])
def test_empty_and_whitespace_code_preserve_content(*, content: str) -> None:
    rich = _message([types.RichBlockParagraph(text=types.RichTextCode(text=content))])

    assert rich.markdown == f"<code>{content}</code>"


@pytest.mark.parametrize("block", [False, True])
def test_unknown_format_in_code_warns_and_preserves_text(*, block: bool) -> None:
    text = types.RichTextUnsupported(
        original_type="TextFuture",
        text="x < y",
    )

    node = (
        types.RichBlockPreformatted(text=text)
        if block
        else types.RichBlockParagraph(text=types.RichTextCode(text=text))
    )

    with pytest.warns(UserWarning, match="TextFuture"):
        assert "x &lt; y" in _message([node]).html


def test_unknown_list_item_warns_with_its_original_type() -> None:

    class PageListItemFuture:
        pass

    parsed = asyncio.run(types.RichBlockListItem._parse_list_item(None, PageListItemFuture()))
    rich = _message([types.RichBlockList(items=[parsed])])

    with pytest.warns(UserWarning, match="PageListItemFuture"):
        assert rich.html == ""


@pytest.mark.parametrize("content", ["    hello", "\thello", ""])
def test_indentation_and_empty_paragraphs_remain_paragraphs(*, content: str) -> None:
    assert _message([types.RichBlockParagraph(text=content)]).markdown == f"<p>{content}</p>"


def test_compact_table_flag_is_preserved() -> None:
    rich = _message(
        [
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="A",
                            is_header=True,
                        )
                    ]
                ],
                is_compact=True,
            )
        ]
    )

    assert rich.html == "<table compact><tr><th>A</th></tr></table>"
    assert rich.markdown == rich.html


def test_received_blocks_with_empty_captions_render_without_them() -> None:
    empty_caption = raw.types.PageCaption(
        text=raw.types.TextEmpty(),
        credit=raw.types.TextEmpty(),
    )

    size = raw.types.PhotoSize(
        type="x",
        w=10,
        h=20,
        size=12,
    )

    photo = raw.types.Photo(
        id=3,
        access_hash=4,
        file_reference=b"ref",
        date=1,
        dc_id=2,
        sizes=[size],
    )

    photo_block = raw.types.PageBlockPhoto(
        photo_id=3,
        caption=empty_caption,
    )

    header = raw.types.PageTableCell(
        text=raw.types.TextPlain(text="Status"),
        header=True,
    )

    table = raw.types.PageBlockTable(
        title=raw.types.TextEmpty(),
        rows=[
            raw.types.PageTableRow(cells=[header]),
            raw.types.PageTableRow(
                cells=[raw.types.PageTableCell(text=raw.types.TextPlain(text="Ready"))]
            ),
        ],
    )

    quote = raw.types.PageBlockBlockquote(
        text=raw.types.TextPlain(text="Quote"),
        caption=raw.types.TextEmpty(),
    )

    blocks = [
        asyncio.run(types.RichBlock._parse(None, photo_block, photos={3: photo})),
        asyncio.run(types.RichBlock._parse(None, table)),
        asyncio.run(types.RichBlock._parse(None, quote)),
    ]

    assert _message([*blocks]).markdown == (
        "![](tg://photo?id=media_1)\n\n| Status |\n| :--- |\n| Ready |\n\n> Quote"
    )


def test_caption_with_empty_credit_has_no_cite() -> None:
    caption = types.RichBlockCaption(
        text="Rome",
        credit="",
    )

    rich = _message(
        [
            types.RichBlockPhoto(
                photo=SimpleNamespace(file_id="fid"),
                caption=caption,
            )
        ]
    )

    assert (
        rich.html
        == '<figure><img src="tg://photo?id=media_1"/><figcaption>Rome</figcaption></figure>'
    )


def test_mention_without_its_user_warns_and_keeps_text() -> None:
    mention = types.RichTextTextMention(
        text="Bob",
        user=None,
    )

    rich = _message([types.RichBlockParagraph(text=mention)])

    with pytest.warns(UnsupportedRichContentWarning, match="RichTextTextMention"):
        assert rich.html == "<p>Bob</p>"


def test_received_photo_missing_from_photos_warns_and_is_skipped() -> None:
    caption = raw.types.PageCaption(
        text=raw.types.TextEmpty(),
        credit=raw.types.TextEmpty(),
    )

    photo_block = raw.types.PageBlockPhoto(
        photo_id=5,
        caption=caption,
    )

    rich = _message([asyncio.run(types.RichBlock._parse(None, photo_block, photos={}))])

    with pytest.warns(UnsupportedRichContentWarning, match="PageBlockPhoto"):
        assert rich.html == ""


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="h",
                            is_header=True,
                        )
                    ],
                    [types.RichBlockTableCell(text=types.RichTextCode(text="a|b"))],
                ]
            ),
            "<table><tr><th>h</th></tr><tr><td><code>a&#124;b</code></td></tr></table>",
            id="table-with-pipe-in-code",
        ),
        pytest.param(
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="3.",
                        blocks=[types.RichBlockParagraph(text="x")],
                    )
                ]
            ),
            '<ol><li value="3"><p>x</p></li></ol>',
            id="ordered-label-number",
        ),
        pytest.param(
            types.RichBlockParagraph(text=types.RichTextBold(text=" x")),
            "<b> x</b>",
            id="bold-with-edge-space",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="code",
                language="py`x",
            ),
            '<pre><code class="language-py`x">code</code></pre>',
            id="code-language-with-backtick",
        ),
    ],
)
def test_markdown_falls_back_to_html_where_markdown_cannot_say_it(
    block: types.RichBlock,
    expected: str,
) -> None:
    assert _message([block]).markdown == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            ["use", types.RichTextCode(text="f(*a, **k)"), "."],
            "use<code>f&#40;&#42;a, &#42;&#42;k&#41;</code>\\.",
            id="code-next-to-text",
        ),
        pytest.param(
            types.RichTextCode(text="a*b*\nc"),
            "<code>a&#42;b&#42;&#10;c</code>",
            id="code-with-newline",
        ),
        pytest.param(
            types.RichTextUrl(
                text=["run ", types.RichTextCode(text="a*b*c")],
                url="https://t.me",
            ),
            '<a href="https://t.me">run <code>a&#42;b&#42;c</code></a>',
            id="code-inside-link",
        ),
        pytest.param(
            ["x = ", types.RichTextMathematicalExpression(expression="\\{a*b*c\\}")],
            "x \\= <tg-math>&#92;&#123;a&#42;b&#42;c&#92;&#125;</tg-math>",
            id="formula-with-backslash-and-star",
        ),
    ],
)
def test_markdown_protects_code_and_formula_content(
    text: types.RichText,
    expected: str,
) -> None:
    assert _message([types.RichBlockParagraph(text=text)]).markdown == expected


# A raw newline would end the heading or list item, and a blank line the paragraph.
@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(
            types.RichBlockSectionHeading(
                text=["Title ", types.RichTextCode(text="a\nb")],
                size=2,
            ),
            "## Title <code>a&#10;b</code>",
            id="heading-with-code",
        ),
        pytest.param(
            types.RichBlockSectionHeading(
                text=["f ", types.RichTextMathematicalExpression(expression="a\nb")],
                size=1,
            ),
            "# f <tg-math>a&#10;b</tg-math>",
            id="heading-with-formula",
        ),
        pytest.param(
            types.RichBlockSectionHeading(
                text=types.RichTextUrl(
                    text="u",
                    url="https://t.me/a\nb",
                ),
                size=2,
            ),
            '## <a href="https://t.me/a&#10;b">u</a>',
            id="heading-with-link-address",
        ),
        pytest.param(
            types.RichBlockParagraph(text=["x ", types.RichTextCode(text="a\n\nb")]),
            "x <code>a&#10;&#10;b</code>",
            id="paragraph-with-code",
        ),
        pytest.param(
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=[
                            types.RichBlockParagraph(text=["x ", types.RichTextCode(text="a\n\nb")])
                        ],
                    )
                ]
            ),
            "- x <code>a&#10;&#10;b</code>",
            id="list-item-with-code",
        ),
        pytest.param(
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="h",
                            is_header=True,
                        ),
                    ],
                    [types.RichBlockTableCell(text=types.RichTextCode(text="a\nb"))],
                ]
            ),
            "| h |\n| :--- |\n| <code>a&#10;b</code> |",
            id="table-cell-with-code",
        ),
    ],
)
def test_markdown_keeps_a_newline_in_code_inside_its_block(
    *,
    block: types.RichBlock,
    expected: str,
) -> None:
    assert _message([block]).markdown == expected


def test_html_keeps_code_and_formula_content_literal() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(
                text=[
                    types.RichTextCode(text="f(*a)\nb"),
                    types.RichTextMathematicalExpression(expression="\\{a*b\\}"),
                ]
            )
        ]
    )

    assert rich.html == "<p><code>f(*a)\nb</code><tg-math>\\{a*b\\}</tg-math></p>"


def test_table_cell_without_text_keeps_its_column() -> None:
    header_row = raw.types.PageTableRow(
        cells=[
            raw.types.PageTableCell(
                text=raw.types.TextPlain(text=name),
                header=True,
            )
            for name in ("A", "B", "C")
        ],
    )
    # `pageTableCell` carries `text` under a flag, so a cell can arrive with none.
    body_row = raw.types.PageTableRow(
        cells=[
            raw.types.PageTableCell(),
            raw.types.PageTableCell(text=raw.types.TextPlain(text="b2")),
            raw.types.PageTableCell(text=raw.types.TextPlain(text="c2")),
        ],
    )

    table = raw.types.PageBlockTable(
        title=raw.types.TextEmpty(),
        rows=[
            header_row,
            body_row,
        ],
    )

    rich = _message([asyncio.run(types.RichBlock._parse(None, table))])

    assert rich.html == (
        "<table>"
        '<tr><th align="left" valign="top">A</th><th align="left" valign="top">B</th>'
        '<th align="left" valign="top">C</th></tr>'
        '<tr><td align="left" valign="top"></td><td align="left" valign="top">b2</td>'
        '<td align="left" valign="top">c2</td></tr>'
        "</table>"
    )

    assert rich.markdown == "| A | B | C |\n| :--- | :--- | :--- |\n|  | b2 | c2 |"


def test_adjacent_lists_stay_two_lists_in_markdown() -> None:
    first = types.RichBlockList(
        items=[
            types.RichBlockListItem(
                label="•",
                blocks=[types.RichBlockParagraph(text=text)],
            )
            for text in ("a", "b")
        ],
    )

    second = types.RichBlockList(
        items=[
            types.RichBlockListItem(
                label="•",
                blocks=[types.RichBlockParagraph(text="c")],
            ),
        ],
    )

    rich = _message(
        [first, second],
    )

    # CommonMark joins `- b` and `- c` across a blank line into one loose list.
    assert rich.markdown == "- a\n- b\n\n<ul><li><p>c</p></li></ul>"
    assert rich.html == "<ul><li><p>a</p></li><li><p>b</p></li></ul>\n<ul><li><p>c</p></li></ul>"


def test_list_after_another_block_stays_markdown() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(text="intro"),
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=[types.RichBlockParagraph(text="c")],
                    ),
                ],
            ),
        ],
    )

    assert rich.markdown == "intro\n\n- c"


def test_to_input_sends_media_through_aliases() -> None:
    photo = types.RichBlockPhoto(photo=SimpleNamespace(file_id=_PHOTO_ID))
    document = types.RichBlockDocument(document=SimpleNamespace(file_id=_DOCUMENT_ID))
    rich = _message(
        [photo, document, photo],
    )

    outgoing = rich.to_input()

    assert outgoing.html == (
        '<img src="tg://photo?id=media_1"/>\n'
        '<tg-document src="tg://document?id=media_2"></tg-document>\n'
        '<img src="tg://photo?id=media_1"/>'
    )

    assert outgoing.media == [
        types.InputRichMessageMedia(
            id="media_1",
            media=types.InputMediaPhoto(media=_PHOTO_ID),
        ),
        types.InputRichMessageMedia(
            id="media_2",
            media=types.InputMediaDocument(media=_DOCUMENT_ID),
        ),
    ]

    written = _write(outgoing)
    photo_file = FileId.decode(_PHOTO_ID)
    document_file = FileId.decode(_DOCUMENT_ID)

    assert written.html == outgoing.html
    assert written.files == [
        raw.types.InputRichFilePhoto(
            id="media_1",
            photo=raw.types.InputPhoto(
                id=photo_file.media_id,
                access_hash=photo_file.access_hash,
                file_reference=photo_file.file_reference,
            ),
        ),
        raw.types.InputRichFileDocument(
            id="media_2",
            document=raw.types.InputDocument(
                id=document_file.media_id,
                access_hash=document_file.access_hash,
                file_reference=document_file.file_reference,
            ),
        ),
    ]


@pytest.mark.parametrize(
    ("block_class", "field", "file_type", "media_class", "scheme"),
    [
        pytest.param(
            types.RichBlockVideo,
            "video",
            FileType.VIDEO,
            types.InputMediaVideo,
            "video",
            id="video",
        ),
        pytest.param(
            types.RichBlockAnimation,
            "animation",
            FileType.ANIMATION,
            types.InputMediaAnimation,
            "video",
            id="animation",
        ),
        pytest.param(
            types.RichBlockAudio,
            "audio",
            FileType.AUDIO,
            types.InputMediaAudio,
            "audio",
            id="audio",
        ),
        pytest.param(
            types.RichBlockVoiceNote,
            "voice_note",
            FileType.VOICE,
            types.InputMediaVoiceNote,
            "audio",
            id="voice-note",
        ),
    ],
)
def test_to_input_media_keeps_the_file_type(
    *,
    block_class: type[types.RichBlock],
    field: str,
    file_type: FileType,
    media_class: type[types.InputMedia],
    scheme: str,
) -> None:
    file_id = FileId(
        file_type=file_type,
        dc_id=2,
        media_id=11,
        access_hash=22,
    ).encode()

    block = block_class(**{field: SimpleNamespace(file_id=file_id)})
    outgoing = _message([block]).to_input(format="markdown")

    assert outgoing.markdown == f"![](tg://{scheme}?id=media_1)"
    assert outgoing.media == [
        types.InputRichMessageMedia(
            id="media_1",
            media=media_class(media=file_id),
        ),
    ]

    assert _write(outgoing).files == [
        raw.types.InputRichFileDocument(
            id="media_1",
            document=raw.types.InputDocument(
                id=11,
                access_hash=22,
                file_reference=b"",
            ),
        ),
    ]


@pytest.mark.parametrize(
    "block",
    [
        pytest.param(
            types.RichBlockParagraph(text=types.RichTextBold(text=[" lead", _UNSUPPORTED_TEXT])),
            id="styled-falls-back",
        ),
        pytest.param(
            types.RichBlockParagraph(text=types.RichTextBold(text=["lead", _UNSUPPORTED_TEXT])),
            id="styled-stays-markdown",
        ),
        pytest.param(
            types.RichBlockParagraph(text=[" lead", _UNSUPPORTED_TEXT]),
            id="paragraph-falls-back",
        ),
        pytest.param(
            types.RichBlockParagraph(text=["lead", _UNSUPPORTED_TEXT]),
            id="paragraph-stays-markdown",
        ),
        pytest.param(
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="h",
                            is_header=True,
                        ),
                    ],
                    [
                        types.RichBlockTableCell(
                            text=[types.RichTextCode(text="a|b"), " ", _UNSUPPORTED_TEXT]
                        )
                    ],
                ],
            ),
            id="table-falls-back",
        ),
        pytest.param(
            types.RichBlockTable(
                cells=[
                    [
                        types.RichBlockTableCell(
                            text="h",
                            is_header=True,
                        ),
                    ],
                    [types.RichBlockTableCell(text=_UNSUPPORTED_TEXT)],
                ],
            ),
            id="table-stays-markdown",
        ),
    ],
)
def test_markdown_warns_once_per_unsupported_node(*, block: types.RichBlock) -> None:
    with pytest.warns(UnsupportedRichContentWarning) as caught:
        _ = _message([block]).markdown

    assert len(caught) == 1


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        pytest.param(
            [
                [types.RichBlockTableCell(text="a"), types.RichBlockTableCell(text="b")],
                [types.RichBlockTableCell(text="c"), types.RichBlockTableCell(text="d")],
            ],
            "<table><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>",
            id="no-header-row",
        ),
        pytest.param(
            [
                [
                    types.RichBlockTableCell(
                        text="h",
                        is_header=True,
                    ),
                ],
                [
                    types.RichBlockTableCell(
                        text="c",
                        valign="middle",
                    ),
                ],
            ],
            '<table><tr><th>h</th></tr><tr><td valign="middle">c</td></tr></table>',
            id="middle-aligned-cell",
        ),
        pytest.param(
            [
                [
                    types.RichBlockTableCell(
                        text="h",
                        is_header=True,
                    ),
                ],
                [
                    types.RichBlockTableCell(
                        text="c",
                        align="center",
                    ),
                ],
            ],
            '<table><tr><th>h</th></tr><tr><td align="center">c</td></tr></table>',
            id="body-cell-aligned-unlike-its-header",
        ),
        pytest.param(
            [
                [
                    types.RichBlockTableCell(
                        text="A",
                        is_header=True,
                        colspan=2,
                    ),
                    types.RichBlockTableCell(
                        text="B",
                        is_header=True,
                    ),
                ],
                [
                    types.RichBlockTableCell(text="x"),
                    types.RichBlockTableCell(
                        text="y",
                        colspan=2,
                    ),
                ],
            ],
            '<table><tr><th colspan="2">A</th><th>B</th></tr><tr><td>x</td><td colspan="2">y</td></tr></table>',
            id="merged-columns",
        ),
        pytest.param(
            [
                [
                    types.RichBlockTableCell(
                        text="A",
                        is_header=True,
                    ),
                    types.RichBlockTableCell(
                        text="B",
                        is_header=True,
                    ),
                ],
                [
                    types.RichBlockTableCell(
                        text="x",
                        rowspan=2,
                    ),
                    types.RichBlockTableCell(text="y"),
                ],
                [types.RichBlockTableCell(text="z"), types.RichBlockTableCell(text="w")],
            ],
            '<table><tr><th>A</th><th>B</th></tr><tr><td rowspan="2">x</td><td>y</td></tr><tr><td>z</td><td>w</td></tr></table>',
            id="merged-rows",
        ),
    ],
)
def test_markdown_keeps_a_table_markdown_cannot_say_as_html(
    *,
    cells: list[list[types.RichBlockTableCell]],
    expected: str,
) -> None:
    assert _message([types.RichBlockTable(cells=cells)]).markdown == expected


def test_a_heading_larger_than_six_is_rejected() -> None:
    rich = _message(
        [
            types.RichBlockSectionHeading(
                text="Title",
                size=7,
            ),
        ],
    )

    with pytest.raises(ValueError, match="between 1 and 6"):
        _ = rich.markdown


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(
            types.RichBlockBlockQuotation(
                blocks=[types.RichBlockParagraph(text="q")],
                credit="Ann",
            ),
            "<blockquote><p>q</p><cite>Ann</cite></blockquote>",
            id="quote-with-credit",
        ),
        pytest.param(
            types.RichBlockPhoto(
                photo=SimpleNamespace(file_id="fid"),
                has_spoiler=True,
            ),
            '<img src="tg://photo?id=media_1" tg-spoiler/>',
            id="spoiler-photo-without-caption",
        ),
    ],
)
def test_markdown_keeps_a_block_markdown_cannot_say_as_html(
    *,
    block: types.RichBlock,
    expected: str,
) -> None:
    assert _message([block]).markdown == expected


async def test_an_ordered_item_without_a_label_is_a_plain_list_item() -> None:
    item = await types.RichBlockListItem._parse_list_item(
        None,
        raw.types.PageListOrderedItemText(text=raw.types.TextPlain(text="a")),
    )

    rich = _message([types.RichBlockList(items=[item])])

    assert rich.html == '<ol><li type="1"><p>a</p></li></ol>'
    assert rich.markdown == rich.html


def _verbatim_blank_lines() -> list[types.RichBlock]:
    return [
        types.RichBlockParagraph(
            text=[
                "x ",
                types.RichTextCode(text="a\n\nb"),
                types.RichTextMathematicalExpression(expression="c\n\nd"),
            ]
        ),
        types.RichBlockPreformatted(
            text="e\n\nf",
            language="python",
        ),
        types.RichBlockMathematicalExpression(expression="g\n\nh"),
    ]


@pytest.mark.parametrize(
    "container",
    [
        pytest.param("ordered-list", id="ordered-list"),
        pytest.param("credited-quote", id="credited-quote"),
        pytest.param("details", id="details"),
        pytest.param("list-after-a-list", id="list-after-a-list"),
    ],
)
def test_markdown_html_block_preserves_verbatim_blank_lines(container: str) -> None:
    children = _verbatim_blank_lines()

    if container == "ordered-list":
        blocks: list[types.RichBlock] = [
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="1.",
                        value=1,
                        blocks=children,
                    ),
                ],
            ),
        ]
    elif container == "credited-quote":
        blocks = [
            types.RichBlockBlockQuotation(
                blocks=children,
                credit="Author",
            ),
        ]
    elif container == "details":
        blocks = [
            types.RichBlockDetails(
                summary="More",
                blocks=children,
            ),
        ]
    else:
        # CommonMark joins two adjacent Markdown lists, so the second one is written as HTML.
        blocks = [
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=[types.RichBlockParagraph(text=["y"])],
                    ),
                ],
            ),
            types.RichBlockList(
                items=[
                    types.RichBlockListItem(
                        label="•",
                        blocks=children,
                    ),
                ],
            ),
        ]

    rich = _message(blocks)

    for tag, first, second in (
        ("code", "a", "b"),
        ("tg-math", "c", "d"),
        ("code", "e", "f"),
        ("tg-math-block", "g", "h"),
    ):
        assert f"{first}&#10;&#10;{second}</{tag}>" in rich.markdown
        assert f"{first}\n\n{second}</{tag}>" in rich.html

    # The first list of `list-after-a-list` is Markdown, so its own blank line is the block break.
    html_block = rich.markdown.removeprefix("- y\n\n")
    assert "\n\n" not in html_block


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(
            types.RichBlockMathematicalExpression(expression="\\{a*b\\}"),
            "<tg-math-block>&#92;&#123;a&#42;b&#92;&#125;</tg-math-block>",
            id="formula-block",
        ),
        pytest.param(
            types.RichBlockThinking(text="a *b* c"),
            "<tg-thinking>a &#42;b&#42; c</tg-thinking>",
            id="thinking",
        ),
        pytest.param(
            types.RichBlockCollage(
                blocks=[],
                caption=types.RichBlockCaption(
                    text="see *this*",
                    credit="",
                ),
            ),
            "<tg-collage><figcaption>see &#42;this&#42;</figcaption></tg-collage>",
            id="collage-caption",
        ),
    ],
)
def test_markdown_protects_literals_inside_telegram_block_tags(
    *,
    block: types.RichBlock,
    expected: str,
) -> None:
    # CommonMark knows no `tg-*` block tag, so it reads Markdown inside one.
    assert _message([block]).markdown == expected


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        pytest.param(
            types.RichBlockParagraph(text="one\r\rtwo"),
            "one&#13;&#13;two",
            id="paragraph",
        ),
        pytest.param(
            types.RichBlockSectionHeading(
                text="Title\rbody",
                size=1,
            ),
            "# Title&#13;body",
            id="heading",
        ),
        pytest.param(
            types.RichBlockParagraph(text=types.RichTextCode(text="a\rb")),
            "<code>a&#13;b</code>",
            id="inline-code",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="a\rb",
                language="",
            ),
            "<pre>a&#13;b</pre>",
            id="code-block",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="code",
                language="py\nthon",
            ),
            '<pre><code class="language-py&#10;thon">code</code></pre>',
            id="language-with-newline",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="code",
                language="py\rthon",
            ),
            '<pre><code class="language-py&#13;thon">code</code></pre>',
            id="language-with-carriage-return",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="code",
                language="a&b",
            ),
            '<pre><code class="language-a&amp;b">code</code></pre>',
            id="language-with-ampersand",
        ),
        pytest.param(
            types.RichBlockPreformatted(
                text="code",
                language="c\\+\\+",
            ),
            '<pre><code class="language-c\\+\\+">code</code></pre>',
            id="language-with-backslash",
        ),
    ],
)
def test_markdown_keeps_a_carriage_return_inside_its_block(
    *,
    block: types.RichBlock,
    expected: str,
) -> None:
    # CommonMark ends a line at a bare `\r` as at `\n`.
    assert _message([block]).markdown == expected


def test_markdown_keeps_the_spaces_around_inline_code() -> None:
    rich = _message([types.RichBlockParagraph(text=["x ", types.RichTextCode(text=" a "), " y"])])

    assert rich.markdown == "x `  a  ` y"


def test_markdown_nests_the_same_style_as_html() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(
                text=types.RichTextStrikethrough(
                    text=[
                        "a ",
                        types.RichTextStrikethrough(text="b"),
                        " c",
                    ],
                ),
            ),
        ]
    )

    assert rich.markdown == "<s>a <s>b</s> c</s>"


def test_html_writes_a_carriage_return_as_an_entity() -> None:
    rich = _message(
        [
            types.RichBlockParagraph(
                text=types.RichTextUrl(
                    text="t\rx",
                    url="https://e.com/a\rb",
                ),
            ),
        ]
    )

    assert rich.html == '<p><a href="https://e.com/a&#13;b">t&#13;x</a></p>'
