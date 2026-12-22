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

import pyrogram
from pyrogram import raw, types


@pytest.mark.parametrize(
    ("reaction", "expected"),
    [
        pytest.param(raw.types.ReactionEmpty(), None, id="empty"),
        pytest.param(
            raw.types.ReactionEmoji(emoticon="👍"),
            types.Reaction(emoji="👍"),
            id="emoji",
        ),
    ],
)
@pytest.mark.asyncio
async def test_a_suggested_reaction_area_with_an_empty_reaction_has_no_reaction(
    reaction: raw.base.Reaction,
    *,
    expected: types.Reaction | None,
) -> None:
    # `Reaction._parse` raises `EmptyObjectError` for `reactionEmpty`, so the area
    #  parses it to `None` instead.
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    area = await types.MediaArea._parse(
        client,
        raw.types.MediaAreaSuggestedReaction(
            coordinates=raw.types.MediaAreaCoordinates(
                x=0,
                y=0,
                w=1,
                h=1,
                rotation=0,
            ),
            reaction=reaction,
        ),
        {},
    )

    assert area.reaction == expected
