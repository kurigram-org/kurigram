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

from typing import Final

import pytest

from pyrogram import Client, raw, types
from pyrogram.types.messages_and_media.message import Str

_BOT: Final[raw.types.User] = raw.types.User(
    id=42,
    bot=True,
    first_name="bot",
)

_VERIFICATION: Final[raw.types.BotVerification] = raw.types.BotVerification(
    bot_id=_BOT.id,
    icon=5,
    description=raw.types.TextWithEntities(
        text="ok",
        entities=[],
    ),
)


@pytest.fixture
def client() -> Client:
    return Client(
        name="bot_verification",
        in_memory=True,
    )


@pytest.mark.asyncio
async def test_parse_returns_none_without_a_verification(client: Client) -> None:
    # `userFull` and `channelFull` carry `bot_verification` under a flag, so `User._parse_full`,
    #  `Chat._parse_full_user` and `Chat._parse_full_channel` pass `None` for an unverified peer.
    assert await types.BotVerification._parse(client, None, {}) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("users", "bot"),
    [
        pytest.param({}, None, id="bot-missing-from-users"),
        pytest.param({_BOT.id: _BOT}, _BOT, id="bot-in-users"),
    ],
)
async def test_parse_resolves_the_bot_from_users(
    client: Client,
    *,
    users: dict[int, raw.base.User],
    bot: raw.types.User | None,
) -> None:
    parsed = await types.BotVerification._parse(client, _VERIFICATION, users)

    assert parsed == types.BotVerification(
        bot=await types.User._parse(client, bot),
        custom_emoji_id="5",
        description=types.FormattedText(text=Str("ok")),
    )
