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

from typing import NoReturn

import pytest

import pyrogram
from pyrogram.errors import PeerIdInvalid
from pyrogram.parser.html import HTML


def test_html_unparse_bold() -> None:
    expected: str = "<b>bold</b>"
    text: str = "bold"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BOLD,
                offset=0,
                length=4,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_italic() -> None:
    expected: str = "<i>italic</i>"
    text: str = "italic"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.ITALIC,
                offset=0,
                length=6,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_underline() -> None:
    expected: str = "<u>underline</u>"
    text: str = "underline"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.UNDERLINE,
                offset=0,
                length=9,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_strike() -> None:
    expected: str = "<s>strike</s>"
    text: str = "strike"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.STRIKETHROUGH,
                offset=0,
                length=6,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_spoiler() -> None:
    expected: str = "<tg-spoiler>spoiler</tg-spoiler>"
    text: str = "spoiler"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.SPOILER,
                offset=0,
                length=7,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_url() -> None:
    expected: str = '<a href="https://pyrogram.org/">URL</a>'
    text: str = "URL"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.TEXT_LINK,
                offset=0,
                length=3,
                url="https://pyrogram.org/",
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_code() -> None:
    expected: str = "<code>code</code>"
    text: str = "code"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.CODE,
                offset=0,
                length=4,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_pre() -> None:
    expected: str = """<pre><code class="language-python">for i in range(10):
    print(i)</code></pre>"""

    text: str = """for i in range(10):
    print(i)"""

    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.PRE,
                offset=0,
                length=32,
                language="python",
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_blockquote() -> None:
    expected: str = """<blockquote>Quote text</blockquote>
    from pyrogram"""

    text: str = """Quote text
    from pyrogram"""

    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BLOCKQUOTE,
                offset=0,
                length=10,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_mixed() -> None:
    expected: str = (
        "<b>aaaaaaa<i>aaa<u>bbbb</u></i></b><u><i>bbbbbbccc</i></u><u>ccccccc<s>ddd</s></u><s>ddddd"
        "<tg-spoiler>ddeee</tg-spoiler></s><tg-spoiler>eeeeeeefff</tg-spoiler>ffff"
        "<code>fffggggggg</code>ggghhhhhhhhhh"
    )

    text: str = "aaaaaaaaaabbbbbbbbbbccccccccccddddddddddeeeeeeeeeeffffffffffgggggggggghhhhhhhhhh"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BOLD,
                offset=0,
                length=14,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.ITALIC,
                offset=7,
                length=7,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.UNDERLINE,
                offset=10,
                length=4,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.UNDERLINE,
                offset=14,
                length=9,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.ITALIC,
                offset=14,
                length=9,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.UNDERLINE,
                offset=23,
                length=10,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.STRIKETHROUGH,
                offset=30,
                length=3,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.STRIKETHROUGH,
                offset=33,
                length=10,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.SPOILER,
                offset=38,
                length=5,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.SPOILER,
                offset=43,
                length=10,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.CODE,
                offset=57,
                length=10,
            ),
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_escaped() -> None:
    expected: str = "<b>&lt;b&gt;bold&lt;/b&gt;</b>"
    text: str = "<b>bold</b>"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BOLD,
                offset=0,
                length=11,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_escaped_nested() -> None:
    expected: str = "<b>&lt;b&gt;bold <u>&lt;u&gt;underline&lt;/u&gt;</u> bold&lt;/b&gt;</b>"
    text: str = "<b>bold <u>underline</u> bold</b>"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BOLD,
                offset=0,
                length=33,
            ),
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.UNDERLINE,
                offset=8,
                length=16,
            ),
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_no_entities() -> None:
    expected: str = "text"
    text: str = "text"
    entities: list[pyrogram.types.MessageEntity] = []

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_drops_an_empty_entity() -> None:
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.BOLD,
            offset=1,
            length=0,
        ),
    ]

    assert (
        HTML.unparse(
            text="ab",
            entities=entities,
        )
        == "ab"
    )


def test_html_unparse_escapes_the_text_outside_every_entity() -> None:
    expected: str = "&lt;a&gt; <b>&lt;b&gt;</b> &lt;c&gt;"
    text: str = "<a> <b> <c>"
    entities = pyrogram.types.List(
        [
            pyrogram.types.MessageEntity(
                type=pyrogram.enums.MessageEntityType.BOLD,
                offset=4,
                length=3,
            )
        ]
    )

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_escapes_a_message_without_entities() -> None:
    expected: str = "&lt;b&gt;"
    text: str = "<b>"
    entities: list[pyrogram.types.MessageEntity] = []

    assert (
        HTML.unparse(
            text=text,
            entities=entities,
        )
        == expected
    )


def test_html_unparse_takes_entities_positionally() -> None:
    entities: list[pyrogram.types.MessageEntity] = []

    assert HTML.unparse("text", entities) == "text"


# The parse side. `HTML.parse` needs a client only to resolve a `tg://user` mention,
#  so every test past the mention tests passes `None`.


async def test_html_parse_resolves_a_mention_through_the_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = pyrogram.Client(
        name="html_parse_mention",
        in_memory=True,
    )

    resolved: list[int | str] = []

    async def resolve_peer(peer_id: int | str) -> pyrogram.raw.types.InputPeerUser:
        resolved.append(peer_id)

        return pyrogram.raw.types.InputPeerUser(
            user_id=123,
            access_hash=456,
        )

    monkeypatch.setattr(client, "resolve_peer", resolve_peer)

    parsed = await HTML(client).parse('<a href="tg://user?id=123">x</a>')

    assert resolved == [123]
    assert parsed["message"] == "x"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.InputMessageEntityMentionName(
                offset=0,
                length=1,
                user_id=pyrogram.raw.types.InputPeerUser(
                    user_id=123,
                    access_hash=456,
                ),
            )
        ),
    ]


async def test_html_parse_drops_a_mention_the_client_cannot_resolve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = pyrogram.Client(
        name="html_parse_mention",
        in_memory=True,
    )

    async def resolve_peer(peer_id: int | str) -> NoReturn:
        raise PeerIdInvalid

    monkeypatch.setattr(client, "resolve_peer", resolve_peer)

    parsed = await HTML(client).parse('<a href="tg://user?id=123">x</a> <b>y</b>')

    assert parsed["message"] == "x y"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityBold(
                offset=2,
                length=1,
            )
        ),
    ]


@pytest.mark.parametrize(
    ("href", "user_id"),
    [
        pytest.param("tg://user?id=123", 123, id="canonical"),
        pytest.param("tg://user?id=123&amp;x=1", 123, id="extra-parameter"),
        pytest.param("tg://user?x=1&amp;id=123", 123, id="id-not-first"),
        pytest.param("TG://USER?ID=123", 123, id="upper-case"),
        pytest.param("tg:user?id=123", 123, id="no-slashes"),
        pytest.param("tg://user/?id=123#x", 123, id="trailing-slash-and-fragment"),
        pytest.param("tg://user?id=1099511627775", 1099511627775, id="largest-user-id"),
    ],
)
async def test_html_parse_reads_a_mention_link_as_tdlib_does(
    monkeypatch: pytest.MonkeyPatch,
    href: str,
    user_id: int,
) -> None:
    client = pyrogram.Client(
        name="html_parse_mention",
        in_memory=True,
    )

    async def resolve_peer(peer_id: int) -> pyrogram.raw.types.InputPeerUser:
        return pyrogram.raw.types.InputPeerUser(
            user_id=peer_id,
            access_hash=456,
        )

    monkeypatch.setattr(client, "resolve_peer", resolve_peer)

    parsed = await HTML(client).parse(f'<a href="{href}">x</a>')

    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.InputMessageEntityMentionName(
                offset=0,
                length=1,
                user_id=pyrogram.raw.types.InputPeerUser(
                    user_id=user_id,
                    access_hash=456,
                ),
            )
        ),
    ]


@pytest.mark.parametrize(
    "href",
    [
        pytest.param("tg://user?id=123abc", id="id-with-letters"),
        pytest.param("tg://user?id=", id="empty-id"),
        pytest.param("tg://user?id=0123", id="leading-zero"),
        pytest.param("tg://user?id=0", id="zero"),
        pytest.param("tg://user?id=\u0661\u0662\u0663", id="non-ascii-digits"),
        pytest.param("tg://users?id=123", id="other-host"),
        pytest.param("tg://user#?id=123", id="query-in-fragment"),
        pytest.param("https://t.me/user?id=123", id="other-scheme"),
        pytest.param("//user?id=123", id="no-scheme"),
        pytest.param("tg://user?id=1099511627776", id="id-past-max-user-id"),
        pytest.param("tg://user?id=99999999999999999999", id="id-past-64-bits"),
        # `int()` refuses a string past 4300 digits with `ValueError`.
        pytest.param(f"tg://user?id={'1' * 5000}", id="id-past-int-digit-limit"),
    ],
)
async def test_html_parse_keeps_a_link_naming_no_user_a_text_link(href: str) -> None:
    parsed = await HTML(None).parse(f'<a href="{href}">x</a>')

    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityTextUrl(
                offset=0,
                length=1,
                url=href,
            )
        ),
    ]


async def test_html_parse_spoiler() -> None:
    expected = pyrogram.raw.types.MessageEntitySpoiler(
        offset=0,
        length=1,
    )

    parsed = await HTML(None).parse('<span class="tg-spoiler">s</span>')

    assert parsed["message"] == "s"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_tg_spoiler_tag() -> None:
    expected = pyrogram.raw.types.MessageEntitySpoiler(
        offset=0,
        length=1,
    )

    parsed = await HTML(None).parse("<tg-spoiler>s</tg-spoiler>")

    assert parsed["message"] == "s"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_span_without_the_spoiler_class_is_not_an_entity() -> None:
    parsed = await HTML(None).parse('<span class="other">s</span>')

    assert parsed["message"] == '<span class="other">s</span>'
    assert parsed["entities"] is None


async def test_html_parse_plain_span_inside_a_spoiler_span_does_not_end_it() -> None:
    expected = pyrogram.raw.types.MessageEntitySpoiler(
        offset=0,
        length=16,
    )

    parsed = await HTML(None).parse('<span class="tg-spoiler">a<span>b</span>c</span>')

    assert parsed["message"] == "a<span>b</span>c"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_pre_with_language() -> None:
    expected = pyrogram.raw.types.MessageEntityPre(
        offset=0,
        length=3,
        language="python",
    )

    parsed = await HTML(None).parse('<pre><code class="language-python">x=1</code></pre>')

    assert parsed["message"] == "x=1"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_pre_without_language() -> None:
    expected = pyrogram.raw.types.MessageEntityPre(
        offset=0,
        length=3,
        language="",
    )

    parsed = await HTML(None).parse("<pre>x=1</pre>")

    assert parsed["message"] == "x=1"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_code_outside_a_pre_stays_code() -> None:
    expected = pyrogram.raw.types.MessageEntityCode(
        offset=0,
        length=3,
    )

    parsed = await HTML(None).parse("<code>x=1</code>")

    assert parsed["message"] == "x=1"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_unclosed_pre_keeps_its_code() -> None:
    expected = pyrogram.raw.types.MessageEntityCode(
        offset=5,
        length=3,
    )

    parsed = await HTML(None).parse('<pre><code class="language-python">x=1</code>')

    assert parsed["message"] == "<pre>x=1"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_code_covering_part_of_a_pre_is_not_its_language() -> None:
    expected = [
        pyrogram.raw.types.MessageEntityPre(
            offset=0,
            length=4,
            language="",
        ),
        pyrogram.raw.types.MessageEntityCode(
            offset=0,
            length=3,
        ),
    ]

    parsed = await HTML(None).parse('<pre><code class="language-python">x=1</code>;</pre>')

    assert parsed["message"] == "x=1;"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(entity) for entity in expected
    ]


@pytest.mark.parametrize(
    ("markup", "language"),
    [
        pytest.param('<pre language="python"><code>x=1</code></pre>', "python", id="bare-code"),
        pytest.param('<pre><code class="other">x=1</code></pre>', "", id="class-without-language"),
        pytest.param('<pre><code class="language-">x=1</code></pre>', "", id="empty-language"),
    ],
)
async def test_html_parse_code_without_a_language_does_not_fold_into_a_pre(
    markup: str,
    language: str,
) -> None:
    expected = [
        pyrogram.raw.types.MessageEntityPre(
            offset=0,
            length=3,
            language=language,
        ),
        pyrogram.raw.types.MessageEntityCode(
            offset=0,
            length=3,
        ),
    ]

    parsed = await HTML(None).parse(markup)

    assert parsed["message"] == "x=1"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(entity) for entity in expected
    ]


async def test_html_parse_expandable_blockquote() -> None:
    expected = pyrogram.raw.types.MessageEntityBlockquote(
        offset=0,
        length=1,
        collapsed=True,
    )

    parsed = await HTML(None).parse("<blockquote expandable>q</blockquote>")

    assert parsed["message"] == "q"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_keeps_an_unknown_tag_as_text() -> None:
    parsed = await HTML(None).parse("<marquee>x</marquee>")

    assert parsed["message"] == "<marquee>x</marquee>"
    assert parsed["entities"] is None


async def test_html_parse_keeps_an_unclosed_tag_as_text() -> None:
    parsed = await HTML(None).parse("<b>unclosed")

    assert parsed["message"] == "<b>unclosed"
    assert parsed["entities"] is None


async def test_html_parse_keeps_an_unopened_end_tag_as_text() -> None:
    parsed = await HTML(None).parse("unopened</b>")

    assert parsed["message"] == "unopened</b>"
    assert parsed["entities"] is None


async def test_html_parse_empty_markup() -> None:
    parsed = await HTML(None).parse("")

    assert parsed["message"] == ""
    assert parsed["entities"] is None


@pytest.mark.parametrize(
    "markup",
    [
        pytest.param("x</B>", id="uppercase-end-tag"),
        pytest.param("x</b >", id="end-tag-with-a-space"),
        pytest.param("x\nyz</B>\nw</I>", id="end-tags-on-later-lines"),
        pytest.param("x</ i>", id="end-tag-read-as-a-comment"),
        pytest.param("x<![CDATA[y]]>", id="cdata"),
        pytest.param("x<!doctype html>", id="declaration"),
        pytest.param("x<?y>", id="processing-instruction"),
        pytest.param("x<br/>y", id="self-closing-tag"),
    ],
)
async def test_html_parse_keeps_markup_without_an_entity_as_typed(markup: str) -> None:
    parsed = await HTML(None).parse(markup)

    assert parsed["message"] == markup
    assert parsed["entities"] is None


async def test_html_parse_resolves_a_character_reference_once() -> None:
    expected = pyrogram.raw.types.MessageEntityBold(
        offset=0,
        length=4,
    )

    parsed = await HTML(None).parse("<b>&amp;lt;</b>")

    assert parsed["message"] == "&lt;"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_keeps_the_whitespace_inside_a_tag() -> None:
    expected = pyrogram.raw.types.MessageEntityBold(
        offset=0,
        length=3,
    )

    parsed = await HTML(None).parse("<b>\n x</b>")

    assert parsed["message"] == "\n x"
    assert [repr(entity) for entity in parsed["entities"] or []] == [repr(expected)]


async def test_html_parse_drops_an_empty_entity() -> None:
    parsed = await HTML(None).parse("<b></b>x")

    assert parsed["message"] == "x"
    assert parsed["entities"] is None


def test_html_unparse_crossed_entities() -> None:
    # Crossing, not nesting: the italic starts inside the bold and ends outside it.
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.BOLD,
            offset=0,
            length=5,
        ),
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.ITALIC,
            offset=3,
            length=7,
        ),
    ]

    assert (
        HTML.unparse(
            text="abcdefghij",
            entities=entities,
        )
        == "<b>abc<i>de</b>fghij</i>"
    )


async def test_html_crossed_entities_round_trip() -> None:
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.BOLD,
            offset=0,
            length=5,
        ),
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.ITALIC,
            offset=3,
            length=7,
        ),
    ]

    parsed = await HTML(None).parse(
        HTML.unparse(
            text="abcdefghij",
            entities=entities,
        )
    )

    assert parsed["message"] == "abcdefghij"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityBold(
                offset=0,
                length=5,
            )
        ),
        repr(
            pyrogram.raw.types.MessageEntityItalic(
                offset=3,
                length=7,
            )
        ),
    ]


async def test_html_crossed_entity_closing_where_a_same_type_entity_opens_round_trip() -> None:
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.BOLD,
            offset=0,
            length=5,
        ),
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.ITALIC,
            offset=3,
            length=5,
        ),
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.BOLD,
            offset=5,
            length=2,
        ),
    ]

    parsed = await HTML(None).parse(
        HTML.unparse(
            text="abcdefghij",
            entities=entities,
        )
    )

    assert parsed["message"] == "abcdefghij"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityBold(
                offset=0,
                length=5,
            )
        ),
        repr(
            pyrogram.raw.types.MessageEntityItalic(
                offset=3,
                length=5,
            )
        ),
        repr(
            pyrogram.raw.types.MessageEntityBold(
                offset=5,
                length=2,
            )
        ),
    ]


@pytest.mark.parametrize(
    "markup",
    [
        pytest.param('<tg-emoji emoji-id="5368324170671202286">👍</tg-emoji>', id="bot-api-tag"),
        pytest.param('<emoji id="5368324170671202286">👍</emoji>', id="pyrogram-tag"),
    ],
)
async def test_html_parse_custom_emoji(markup: str) -> None:
    parsed = await HTML(None).parse(markup)

    assert parsed["message"] == "👍"
    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityCustomEmoji(
                offset=0,
                length=2,
                document_id=5368324170671202286,
            )
        ),
    ]


@pytest.mark.parametrize(
    "markup",
    [
        pytest.param('<tg-emoji emoji-id="abc">x</tg-emoji>', id="emoji-id-letters"),
        pytest.param('<tg-emoji emoji-id="\u00b2">x</tg-emoji>', id="emoji-id-superscript-digit"),
        pytest.param('<tg-time unix="1" format="xyz">x</tg-time>', id="date-time-format"),
        pytest.param('<tg-time unix="\u00b2">x</tg-time>', id="date-time-superscript-digit"),
        pytest.param(
            '<tg-emoji emoji-id="9223372036854775808">x</tg-emoji>',
            id="emoji-id-past-long",
        ),
        pytest.param('<tg-time unix="2147483648">x</tg-time>', id="date-time-past-int"),
        # `int()` refuses a string past 4300 digits with `ValueError`.
        pytest.param(
            f'<tg-emoji emoji-id="{"1" * 5000}">x</tg-emoji>',
            id="emoji-id-past-int-digit-limit",
        ),
        pytest.param(
            f'<tg-time unix="{"1" * 5000}">x</tg-time>',
            id="date-time-past-int-digit-limit",
        ),
    ],
)
async def test_html_parse_keeps_malformed_emoji_and_date_time_markup_as_text(markup: str) -> None:
    parsed = await HTML(None).parse(markup)

    assert parsed["message"] == markup
    assert parsed["entities"] is None


async def test_html_parse_writes_emoji_and_date_time_at_their_tl_bounds() -> None:
    # `document_id:long` and `date:int` in `main_api.tl`.
    parsed = await HTML(None).parse(
        '<tg-emoji emoji-id="9223372036854775807">x</tg-emoji><tg-time unix="2147483647">y</tg-time>'
    )

    entities: list[pyrogram.raw.base.MessageEntity] = parsed["entities"] or []

    assert [repr(entity) for entity in entities] == [
        repr(
            pyrogram.raw.types.MessageEntityCustomEmoji(
                offset=0,
                length=1,
                document_id=9223372036854775807,
            )
        ),
        repr(
            pyrogram.raw.types.MessageEntityFormattedDate(
                offset=1,
                length=1,
                date=2147483647,
                relative=False,
                short_time=False,
                long_time=False,
                short_date=False,
                long_date=False,
                day_of_week=False,
            )
        ),
    ]

    assert all(entity.write() for entity in entities)


async def test_html_url_with_markup_characters_round_trip() -> None:
    url: str = 'https://x.com/?q="a"&amp;b'
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.TEXT_LINK,
            offset=0,
            length=1,
            url=url,
        ),
    ]

    parsed = await HTML(None).parse(
        HTML.unparse(
            text="x",
            entities=entities,
        )
    )

    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityTextUrl(
                offset=0,
                length=1,
                url=url,
            )
        )
    ]


async def test_html_pre_language_with_a_quote_round_trip() -> None:
    entities = [
        pyrogram.types.MessageEntity(
            type=pyrogram.enums.MessageEntityType.PRE,
            offset=0,
            length=1,
            language='a"b',
        ),
    ]

    parsed = await HTML(None).parse(
        HTML.unparse(
            text="x",
            entities=entities,
        )
    )

    assert [repr(entity) for entity in parsed["entities"] or []] == [
        repr(
            pyrogram.raw.types.MessageEntityPre(
                offset=0,
                length=1,
                language='a"b',
            )
        )
    ]
