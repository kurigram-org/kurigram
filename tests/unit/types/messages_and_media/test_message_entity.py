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

import itertools
from typing import Final

import pytest

from pyrogram import Client, enums, raw, types
from pyrogram.parser.entities import date_time_flags

# Every format the Bot API defines: `r`, or an optional weekday, date width and time width.
_DATE_TIME_FORMATS: Final[tuple[str, ...]] = (
    "r",
    *(
        "".join(parts)
        for parts in itertools.product(
            ("", "w"),
            ("", "d", "D"),
            ("", "t", "T"),
        )
    ),
)


def _date_time_entity(date_time_format: str | None) -> types.MessageEntity:
    return types.MessageEntity(
        type=enums.MessageEntityType.DATE_TIME,
        offset=0,
        length=1,
        unix_time=5,
        date_time_format=date_time_format,
    )


@pytest.mark.parametrize(
    ("date_time_format", "expected"),
    [
        pytest.param(
            None,
            raw.types.MessageEntityFormattedDate(
                offset=0,
                length=1,
                date=5,
            ),
            id="no-format",
        ),
        pytest.param(
            "r",
            raw.types.MessageEntityFormattedDate(
                offset=0,
                length=1,
                date=5,
                relative=True,
            ),
            id="relative",
        ),
        pytest.param(
            "wDt",
            raw.types.MessageEntityFormattedDate(
                offset=0,
                length=1,
                date=5,
                day_of_week=True,
                long_date=True,
                short_time=True,
            ),
            id="weekday-long-date-short-time",
        ),
    ],
)
async def test_write_turns_the_date_time_format_into_flags(
    *,
    date_time_format: str | None,
    expected: raw.types.MessageEntityFormattedDate,
) -> None:
    written = await _date_time_entity(date_time_format).write()

    # Compared as TL bytes: a flag the builder left `None` and one `write` set to `False`
    #  serialize the same, while `==` on the objects tells them apart.
    assert written.write() == expected.write()


async def test_write_refuses_a_date_time_format_the_bot_api_does_not_define() -> None:
    with pytest.raises(ValueError, match="Invalid date-time format string: 'zz'"):
        await _date_time_entity("zz").write()


@pytest.mark.parametrize(
    "date_time_format",
    [
        pytest.param(date_time_format, id=date_time_format or "empty")
        for date_time_format in _DATE_TIME_FORMATS
    ],
)
async def test_parse_reads_back_the_date_time_format_write_turned_into_flags(
    date_time_format: str,
) -> None:
    entity = raw.types.MessageEntityFormattedDate(
        offset=0,
        length=1,
        date=5,
        **date_time_flags(date_time_format),
    )

    parsed = await types.MessageEntity._parse(
        Client(
            name="message_entity_probe",
            in_memory=True,
        ),
        entity,
        {},
    )

    assert (parsed.unix_time, parsed.date_time_format) == (5, date_time_format or None)
