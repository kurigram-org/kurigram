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

from datetime import datetime, timezone
from io import BytesIO
from typing import Final

import pytest

from pyrogram import enums, raw, types
from pyrogram.raw.core import TLObject
from pyrogram.methods.messages.send_rich_message import SendRichMessage
from pyrogram.parser import Parser

_TARGET_CHAT_ID: Final[int] = 7
_MENTIONED_USER_ID: Final[int] = 42


class FakeClient(SendRichMessage):
    """A client that records the query handed to `invoke`."""

    def __init__(self) -> None:
        self.captured_query: TLObject | None = None
        self.parser = Parser(self)

    def rnd_id(self) -> int:
        return 1

    async def resolve_peer(self, peer_id: int | str | None) -> raw.base.InputPeer | None:
        if peer_id is None:
            return None

        return raw.types.InputPeerUser(
            user_id=int(peer_id),
            access_hash=99,
        )

    async def invoke(
        self,
        query: TLObject,
        business_connection_id: str | None = None,  # noqa: ARG002 - part of the real signature
    ) -> raw.base.messages.Messages:
        self.captured_query = query

        return raw.types.messages.Messages(
            messages=[],
            chats=[],
            users=[],
            topics=[],
        )


def raw_rich_message(*, part: bool = False) -> raw.types.RichMessage:
    return raw.types.RichMessage(
        blocks=[
            raw.types.PageBlockParagraph(
                text=raw.types.TextConcat(
                    texts=[
                        raw.types.TextPlain(text="Hello "),
                        raw.types.TextMentionName(
                            text=raw.types.TextPlain(text="Pavel"),
                            user_id=_MENTIONED_USER_ID,
                        ),
                    ],
                ),
            ),
        ],
        photos=[
            raw.types.Photo(
                id=1,
                access_hash=2,
                file_reference=b"ref",
                date=0,
                sizes=[],
                dc_id=2,
            ),
        ],
        documents=[
            raw.types.Document(
                id=3,
                access_hash=4,
                file_reference=b"doc",
                date=0,
                mime_type="text/plain",
                size=1,
                dc_id=2,
                attributes=[],
            ),
        ],
        rtl=True,
        part=part,
    )


def received_message(
    client: FakeClient,
    *,
    rich_message: raw.types.RichMessage,
    reply_markup: types.InlineKeyboardMarkup | None = None,
) -> types.Message:
    # Read back from bytes, since a received vector is a `raw.core.List`, not a plain `list`.
    rich_message = TLObject.read(BytesIO(rich_message.write()))

    return types.Message(
        id=5,
        chat=types.Chat(
            id=1,
            type=enums.ChatType.PRIVATE,
        ),
        rich_message=types.RichMessage(
            blocks=[],
            is_rtl=rich_message.rtl,
            is_partial=rich_message.part,
            raw=rich_message,
        ),
        reply_markup=reply_markup,
        client=client,
    )


@pytest.mark.asyncio
async def test_a_rich_message_is_copied_with_its_content() -> None:
    client = FakeClient()
    source = raw_rich_message()

    message = received_message(client, rich_message=source)

    await message.copy(_TARGET_CHAT_ID)

    query = client.captured_query
    assert isinstance(query, raw.functions.messages.SendMessage)

    sent = query.rich_message
    assert isinstance(sent, raw.types.InputRichMessage)
    # `repr`, since `TLObject.__eq__` reads no type.
    assert repr(sent.blocks) == repr(message.rich_message.raw.blocks)
    assert sent.rtl
    # Detecting links again would turn text the sender kept plain into links.
    assert sent.noautolink

    assert sent.documents == [
        raw.types.InputDocument(
            id=3,
            access_hash=4,
            file_reference=b"doc",
        ),
    ]

    assert sent.photos == [
        raw.types.InputPhoto(
            id=1,
            access_hash=2,
            file_reference=b"ref",
        ),
    ]

    assert sent.users == [
        raw.types.InputUser(
            user_id=_MENTIONED_USER_ID,
            access_hash=99,
        ),
    ]

    # The query has to survive the trip to bytes, not only hold the right objects.
    assert query.write()


@pytest.mark.asyncio
async def test_copy_hands_over_an_input_rich_message(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FakeClient()
    sent: list[object] = []

    async def record_rich_message(
        chat_id: int | str,  # noqa: ARG001 - part of the real signature
        rich_message: types.InputRichMessage,
        **kwargs: object,  # noqa: ARG001 - part of the real signature
    ) -> None:
        sent.append(rich_message)

    monkeypatch.setattr(client, "send_rich_message", record_rich_message)

    await received_message(client, rich_message=raw_rich_message()).copy(_TARGET_CHAT_ID)

    # `send_rich_message` takes input types only, so `copy` has to convert first.
    assert [isinstance(rich_message, types.InputRichMessage) for rich_message in sent] == [True]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("arguments", "expected_text"),
    [
        pytest.param({}, "original", id="kept"),
        pytest.param({"reply_markup": None}, None, id="removed"),
        pytest.param(
            {
                "reply_markup": types.InlineKeyboardMarkup(
                    [[types.InlineKeyboardButton("new", url="https://example.com")]]
                )
            },
            "new",
            id="replaced",
        ),
    ],
)
async def test_the_reply_markup_follows_the_sentinel(
    *,
    arguments: dict[str, types.InlineKeyboardMarkup | None],
    expected_text: str | None,
) -> None:
    client = FakeClient()
    message = received_message(
        client,
        rich_message=raw_rich_message(),
        reply_markup=types.InlineKeyboardMarkup(
            [[types.InlineKeyboardButton("original", url="https://example.com")]]
        ),
    )

    await message.copy(_TARGET_CHAT_ID, **arguments)

    markup = client.captured_query.reply_markup
    assert (markup.rows[0].buttons[0].text if markup else None) == expected_text


@pytest.mark.asyncio
async def test_a_partial_rich_message_is_refused() -> None:
    client = FakeClient()
    message = received_message(client, rich_message=raw_rich_message(part=True))

    with pytest.raises(ValueError, match="partial"):
        await message.copy(_TARGET_CHAT_ID)

    assert client.captured_query is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "arguments",
    [
        pytest.param(
            {"schedule_date": datetime(2030, 1, 1, tzinfo=timezone.utc)},
            id="schedule_date",
        ),
        pytest.param({"paid_message_star_count": 10}, id="paid_message_star_count"),
    ],
)
async def test_an_option_a_rich_message_cannot_take_is_refused_rather_than_dropped(
    arguments: dict[str, datetime | int],
) -> None:
    client = FakeClient()
    message = received_message(client, rich_message=raw_rich_message())

    with pytest.raises(ValueError, match=next(iter(arguments))):
        await message.copy(_TARGET_CHAT_ID, **arguments)

    assert client.captured_query is None


@pytest.mark.asyncio
async def test_an_empty_photo_or_document_is_left_out() -> None:
    client = FakeClient()
    source = raw.types.RichMessage(
        blocks=[raw.types.PageBlockParagraph(text=raw.types.TextPlain(text="Hello"))],
        photos=[raw.types.PhotoEmpty(id=1)],
        documents=[raw.types.DocumentEmpty(id=2)],
    )

    await received_message(client, rich_message=source).copy(_TARGET_CHAT_ID)

    sent = client.captured_query.rich_message
    assert (sent.photos, sent.documents) == (None, None)


@pytest.mark.asyncio
async def test_the_reply_thread_and_protection_reach_the_request() -> None:
    client = FakeClient()
    message = received_message(client, rich_message=raw_rich_message())

    await message.copy(
        _TARGET_CHAT_ID,
        message_thread_id=9,
        reply_to_message_id=3,
        reply_to_chat_id=11,
        quote_text="Hello",
        quote_entities=[
            types.MessageEntity(
                type=enums.MessageEntityType.BOLD,
                offset=0,
                length=5,
            ),
        ],
        protect_content=True,
    )

    query = client.captured_query
    assert query.noforwards
    # `repr`, since `TLObject.__eq__` reads only the left side's fields
    #  (`pyrogram/raw/core/tl_object.py:88`).
    assert repr(query.reply_to) == repr(
        raw.types.InputReplyToMessage(
            reply_to_msg_id=3,
            top_msg_id=9,
            reply_to_peer_id=raw.types.InputPeerUser(
                user_id=11,
                access_hash=99,
            ),
            quote_text="Hello",
            quote_entities=[
                raw.types.MessageEntityBold(
                    offset=0,
                    length=5,
                ),
            ],
        ),
    )


@pytest.mark.asyncio
async def test_a_rich_message_built_locally_is_refused() -> None:
    client = FakeClient()
    message = received_message(client, rich_message=raw_rich_message())
    message.rich_message = types.RichMessage(blocks=[])

    with pytest.raises(ValueError, match="received from Telegram"):
        await message.copy(_TARGET_CHAT_ID)

    assert client.captured_query is None


@pytest.mark.asyncio
async def test_text_telegram_detected_is_sent_back_as_text() -> None:
    client = FakeClient()
    detected = raw.types.PageBlockParagraph(
        text=raw.types.TextConcat(
            texts=[
                raw.types.TextPlain(text="see "),
                raw.types.TextAutoUrl(text=raw.types.TextPlain(text="example.com")),
                raw.types.TextBold(
                    text=raw.types.TextMention(text=raw.types.TextPlain(text="@durov"))
                ),
            ],
        ),
    )

    source = raw.types.RichMessage(
        blocks=[detected],
        photos=[],
        documents=[],
    )

    message = received_message(client, rich_message=source)

    await message.copy(_TARGET_CHAT_ID)

    sent = client.captured_query.rich_message
    # `repr`, since `TLObject.__eq__` reads no type, so `TextMention` equals `TextBold`.
    assert repr(sent.blocks) == repr(
        raw.core.List(
            [
                raw.types.PageBlockParagraph(
                    text=raw.types.TextConcat(
                        texts=raw.core.List(
                            [
                                raw.types.TextPlain(text="see "),
                                raw.types.TextPlain(text="example.com"),
                                raw.types.TextBold(text=raw.types.TextPlain(text="@durov")),
                            ]
                        ),
                    ),
                ),
            ]
        )
    )
    # Telegram detects the links again, as it did for the original.
    assert not sent.noautolink
    assert isinstance(message.rich_message.raw.blocks[0].text.texts[1], raw.types.TextAutoUrl)


def received_map(*, caption: str) -> raw.types.PageBlockMap:
    return raw.types.PageBlockMap(
        geo=raw.types.GeoPoint(
            long=30.52,
            lat=50.45,
            access_hash=1,
        ),
        zoom=12,
        w=300,
        h=200,
        caption=raw.types.PageCaption(
            text=raw.types.TextPlain(text=caption),
            credit=raw.types.TextEmpty(),
        ),
    )


def input_map(*, caption: str) -> raw.types.InputPageBlockMap:
    return raw.types.InputPageBlockMap(
        geo=raw.types.InputGeoPoint(
            lat=50.45,
            long=30.52,
        ),
        zoom=12,
        w=300,
        h=200,
        caption=raw.types.PageCaption(
            text=raw.types.TextPlain(text=caption),
            credit=raw.types.TextEmpty(),
        ),
    )


@pytest.mark.asyncio
async def test_a_map_is_sent_back_in_its_input_form() -> None:
    client = FakeClient()
    source = raw.types.RichMessage(
        blocks=[
            received_map(caption="top"),
            raw.types.PageBlockDetails(
                blocks=[received_map(caption="nested")],
                title=raw.types.TextPlain(text="more"),
            ),
        ],
        photos=[],
        documents=[],
    )

    await received_message(client, rich_message=source).copy(_TARGET_CHAT_ID)

    sent = client.captured_query.rich_message
    # Telegram refuses a received `PageBlockMap` with `400 RICH_MESSAGE_BLOCK_INVALID`.
    assert repr(sent.blocks) == repr(
        raw.core.List(
            [
                input_map(caption="top"),
                raw.types.PageBlockDetails(
                    blocks=raw.core.List([input_map(caption="nested")]),
                    title=raw.types.TextPlain(text="more"),
                    open=False,
                ),
            ]
        )
    )


@pytest.mark.asyncio
async def test_a_quote_is_sent_as_written() -> None:
    client = FakeClient()
    message = received_message(client, rich_message=raw_rich_message())

    await message.copy(
        _TARGET_CHAT_ID,
        reply_to_message_id=3,
        quote_text="**Hello**",
    )

    reply_to = client.captured_query.reply_to
    assert (reply_to.quote_text, reply_to.quote_entities) == ("**Hello**", None)
