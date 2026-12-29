from __future__ import annotations as _annotations

import asyncio

import pytest

from pyrogram import raw, types


def _parse_text(
    text: raw.base.RichText | None,
    *,
    users: dict[int, raw.base.User] | None = None,
) -> str | list[types.RichText] | types.RichText | None:
    return asyncio.run(types.RichText._parse(None, text, users))


def _parse_block(
    block: raw.base.PageBlock,
    *,
    photos: dict[int, raw.base.Photo] | None = None,
    documents: dict[int, raw.base.Document] | None = None,
    users: dict[int, raw.base.User] | None = None,
) -> types.RichBlock:
    return asyncio.run(types.RichBlock._parse(None, block, photos, documents, users))


def _mention() -> raw.types.TextMentionName:
    return raw.types.TextMentionName(
        text=raw.types.TextPlain(text="Ada"),
        user_id=42,
    )


def _users() -> dict[int, raw.base.User]:
    return {
        42: raw.types.User(
            id=42,
            first_name="Ada",
            usernames=[],
            restriction_reason=[],
        )
    }


def _caption(text: raw.base.RichText | None = None) -> raw.types.PageCaption:
    return raw.types.PageCaption(
        text=text or raw.types.TextEmpty(),
        credit=raw.types.TextEmpty(),
    )


def test_empty_text_is_readable_empty_string() -> None:
    assert _parse_text(raw.types.TextEmpty()) == ""
    assert _parse_text(None) is None


def test_unknown_text_preserves_type_and_readable_nested_content() -> None:
    class FutureText:
        text = raw.types.TextBold(text=_mention())

    parsed = _parse_text(FutureText(), users=_users())

    assert parsed.original_type == "FutureText"
    assert parsed.text.text.user.id == 42
    assert types.RichText._to_plain_text(parsed) == "Ada"
    assert isinstance(parsed, types.RichTextUnsupported)


def test_unknown_text_and_block_keep_raw_payload() -> None:
    class FutureBlock:
        content: str = "unsupported payload"

    text = _parse_text(FutureBlock())
    block = _parse_block(FutureBlock())

    assert text.original_type == block.original_type == "FutureBlock"
    assert text.text is None
    assert block.raw.content == text.raw.content == "unsupported payload"
    assert types.RichBlockUnsupported().original_type is None


def test_nested_mentions_preserve_users() -> None:
    parsed = _parse_block(
        raw.types.PageBlockParagraph(
            text=raw.types.TextConcat(
                texts=[raw.types.TextBold(text=raw.types.TextItalic(text=_mention()))]
            )
        ),
        users=_users(),
    )

    assert parsed.text[0].text.text.user.id == 42


def test_a_mention_of_an_empty_user_has_no_user() -> None:
    parsed = _parse_block(
        raw.types.PageBlockParagraph(text=raw.types.TextBold(text=_mention())),
        users={42: raw.types.UserEmpty(id=42)},
    )

    assert isinstance(parsed.text.text, types.RichTextTextMention)
    assert parsed.text.text.text == "Ada"
    assert parsed.text.text.user is None


def test_table_caption_and_cells_preserve_mentions() -> None:
    parsed = _parse_block(
        raw.types.PageBlockTable(
            title=_mention(),
            rows=[raw.types.PageTableRow(cells=[raw.types.PageTableCell(text=_mention())])],
        ),
        users=_users(),
    )

    assert parsed.caption.user.id == 42
    assert parsed.cells[0][0].text.user.id == 42


@pytest.mark.parametrize(
    "ordered",
    [
        pytest.param(False, id="bulleted"),
        pytest.param(True, id="ordered"),
    ],
)
def test_nested_list_keeps_media_and_caption_context(*, ordered: bool) -> None:
    document = raw.types.Document(
        id=8,
        access_hash=9,
        file_reference=b"ref",
        date=1,
        mime_type="application/pdf",
        size=12,
        dc_id=2,
        thumbs=[],
        attributes=[raw.types.DocumentAttributeFilename(file_name="sample.pdf")],
    )

    photo = raw.types.Photo(
        id=3,
        access_hash=4,
        file_reference=b"ref",
        date=1,
        dc_id=2,
        sizes=[
            raw.types.PhotoSize(
                type="x",
                w=10,
                h=20,
                size=12,
            )
        ],
    )

    blocks = [
        raw.types.PageBlockDocument(
            document_id=8,
            caption=_caption(_mention()),
        ),
        raw.types.PageBlockPhoto(
            photo_id=3,
            caption=_caption(_mention()),
        ),
    ]

    nested = raw.types.PageBlockList(items=[raw.types.PageListItemBlocks(blocks=blocks)])

    if ordered:
        source = raw.types.PageBlockOrderedList(
            items=[
                raw.types.PageListOrderedItemBlocks(
                    num="1",
                    blocks=[nested],
                )
            ]
        )
    else:
        source = raw.types.PageBlockList(items=[raw.types.PageListItemBlocks(blocks=[nested])])

    parsed = _parse_block(
        source,
        documents={8: document},
        photos={3: photo},
        users=_users(),
    )

    document_block, photo_block = parsed.items[0].blocks[0].items[0].blocks

    assert isinstance(document_block, types.RichBlockDocument)
    assert document_block.document.file_name == "sample.pdf"
    assert document_block.document.mime_type == "application/pdf"
    assert document_block.caption.text.user.id == 42

    assert photo_block.photo.width == 10
    assert photo_block.caption.text.user.id == 42


@pytest.mark.parametrize(
    ("raw_type", "field", "value"),
    [
        pytest.param(raw.types.TextAutoUrl, "url", "https://example.com", id="url"),
        pytest.param(raw.types.TextAutoEmail, "email_address", "ada@example.com", id="email"),
        pytest.param(raw.types.TextAutoPhone, "phone_number", "+123456789", id="phone"),
        pytest.param(raw.types.TextBankCard, "bank_card_number", "1234 5678", id="bank-card"),
    ],
)
def test_automatic_targets_are_plain_strings_with_formatted_display(
    *,
    raw_type: type[
        raw.types.TextAutoUrl
        | raw.types.TextAutoEmail
        | raw.types.TextAutoPhone
        | raw.types.TextBankCard
    ],
    field: str,
    value: str,
) -> None:
    content = raw.types.TextConcat(
        texts=[
            raw.types.TextBold(text=raw.types.TextPlain(text=value[:4])),
            raw.types.TextPlain(text=value[4:]),
        ]
    )

    parsed = _parse_text(raw_type(text=content))

    assert getattr(parsed, field) == value
    assert isinstance(parsed.text[0], types.RichTextBold)
    assert types.RichText._to_plain_text(parsed.text) == value


def test_audio_block_preserves_voice_note_type_and_caption() -> None:
    document = raw.types.Document(
        id=8,
        access_hash=9,
        file_reference=b"ref",
        date=1,
        mime_type="audio/ogg",
        size=12,
        dc_id=2,
        thumbs=[],
        attributes=[
            raw.types.DocumentAttributeAudio(
                duration=3,
                voice=True,
                waveform=b"wave",
            )
        ],
    )

    parsed = _parse_block(
        raw.types.PageBlockAudio(
            audio_id=8,
            caption=_caption(raw.types.TextPlain(text="Voice")),
        ),
        documents={8: document},
    )

    assert isinstance(parsed, types.RichBlockVoiceNote)
    assert parsed.voice_note.duration == 3
    assert parsed.caption.text == "Voice"
