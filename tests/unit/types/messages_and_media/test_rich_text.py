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

import pytest

from pyrogram import raw, types
from pyrogram.parser import UnsupportedRichContentWarning


async def test_a_received_text_image_is_sent_back_as_empty_text() -> None:
    received = raw.types.TextConcat(
        texts=[
            raw.types.TextPlain(text="see "),
            raw.types.TextImage(
                document_id=1,
                w=10,
                h=10,
            ),
        ],
    )

    text = await types.RichText._parse(None, received)
    message = types.InputRichMessage(blocks=[types.InputRichBlockParagraph(text=text)])

    with pytest.warns(UnsupportedRichContentWarning, match="TextImage"):
        result = await message.write(client=None)

    assert result.blocks == [
        raw.types.PageBlockParagraph(
            text=raw.types.TextConcat(
                texts=[
                    raw.types.TextPlain(text="see "),
                    raw.types.TextEmpty(),
                ],
            ),
        ),
    ]


async def test_an_unsupported_text_is_sent_as_its_readable_content() -> None:
    text = types.RichTextUnsupported(
        original_type="TextFuture",
        text=types.RichTextBold(text="kept"),
    )

    with pytest.warns(UnsupportedRichContentWarning, match="TextFuture"):
        written = await text.write(client=None)

    assert written == raw.types.TextBold(text=raw.types.TextPlain(text="kept"))


async def test_a_received_mention_of_an_empty_user_is_sent_back_as_its_text() -> None:
    received = raw.types.TextMentionName(
        text=raw.types.TextPlain(text="Ada"),
        user_id=42,
    )

    text = await types.RichText._parse(None, received, {42: raw.types.UserEmpty(id=42)})
    message = types.InputRichMessage(blocks=[types.InputRichBlockParagraph(text=text)])

    with pytest.warns(UnsupportedRichContentWarning, match="mention without its user"):
        result = await message.write(client=None)

    assert result.blocks == [raw.types.PageBlockParagraph(text=raw.types.TextPlain(text="Ada"))]
