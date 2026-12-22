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

from datetime import datetime
from typing import Final

import pytest

from pyrogram import enums, raw, types

_FORWARD_TIMESTAMP: Final[int] = 1700000000


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        pytest.param(
            raw.types.MessageFwdHeader(
                date=_FORWARD_TIMESTAMP,
                imported=True,
                post_author="Alice",
            ),
            types.MessageOriginImport(
                type=enums.MessageOriginType.IMPORT,
                date=datetime.fromtimestamp(_FORWARD_TIMESTAMP),
                sender_user_name="Alice",
            ),
            id="import-with-author",
        ),
        pytest.param(
            raw.types.MessageFwdHeader(
                date=_FORWARD_TIMESTAMP,
                imported=True,
            ),
            types.MessageOriginImport(
                type=enums.MessageOriginType.IMPORT,
                date=datetime.fromtimestamp(_FORWARD_TIMESTAMP),
            ),
            id="import-without-author",
        ),
        pytest.param(
            raw.types.MessageFwdHeader(
                date=_FORWARD_TIMESTAMP,
                from_name="Bob",
            ),
            types.MessageOriginHiddenUser(
                type=enums.MessageOriginType.HIDDEN_USER,
                date=datetime.fromtimestamp(_FORWARD_TIMESTAMP),
                sender_user_name="Bob",
            ),
            id="hidden-user",
        ),
    ],
)
async def test_message_origin_parse_keeps_type_and_date(
    *,
    header: raw.types.MessageFwdHeader,
    expected: types.MessageOrigin,
) -> None:
    origin = await types.MessageOrigin._parse(None, header, {}, {})

    assert origin == expected
