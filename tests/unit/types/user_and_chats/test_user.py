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

import copy
import pickle
from typing import Final, Protocol

import pytest

import pyrogram
from pyrogram import enums, raw, types
from pyrogram.errors import EmptyObjectError
from pyrogram.types.user_and_chats.user import Link

_URL: Final[str] = "https://example.com"
_TEXT: Final[str] = "label"
_STYLE: Final[enums.ParseMode] = enums.ParseMode.HTML
_LINK: Final[Link] = Link(_URL, _TEXT, _STYLE)

# Protocol 0 and 1 refuse any `__slots__` class that does not define `__getstate__` of its
#  own, `Str` included, so they are not `Link`'s to fix. The default protocol is 5.
#  https://github.com/python/cpython/blob/323c59a5e348347be2ce2b7ea55fcb30bf68b2d3/Lib/copyreg.py#L91-L94
_PICKLE_PROTOCOLS: Final[tuple[int, ...]] = tuple(range(2, pickle.HIGHEST_PROTOCOL + 1))


class Copier(Protocol):
    def __call__(self, link: Link, /) -> Link: ...


def state(link: Link) -> dict[str, str | enums.ParseMode]:
    """Everything a round trip has to bring back, the string half included."""
    # `str.__str__` reads the string the object was built from. `Link.__str__` recomputes it
    #  from the three attributes, so it would agree even with an empty string underneath.
    return {
        "class": type(link).__name__,
        "value": str.__str__(link),
        "url": link.url,
        "text": link.text,
        "style": link.style,
    }


@pytest.mark.parametrize(
    "copier",
    [
        pytest.param(copy.copy, id="copy"),
        pytest.param(copy.deepcopy, id="deepcopy"),
    ],
)
def test_copying_a_link_preserves_its_url_text_and_style(copier: Copier) -> None:
    assert state(copier(_LINK)) == state(_LINK)


@pytest.mark.parametrize(
    "protocol",
    [pytest.param(protocol, id=f"protocol-{protocol}") for protocol in _PICKLE_PROTOCOLS],
)
def test_pickling_a_link_preserves_its_url_text_and_style(protocol: int) -> None:
    round_tripped: Link = pickle.loads(pickle.dumps(_LINK, protocol))

    assert state(round_tripped) == state(_LINK)


@pytest.mark.asyncio
async def test_parse_raises_on_user_empty() -> None:
    with pytest.raises(EmptyObjectError, match="UserEmpty"):
        await types.User._parse(None, raw.types.UserEmpty(id=7))


@pytest.mark.parametrize(
    ("emoji_status", "expected"),
    [
        pytest.param(raw.types.EmojiStatusEmpty(), None, id="empty"),
        pytest.param(raw.types.EmojiStatus(document_id=5), "5", id="custom-emoji"),
    ],
)
@pytest.mark.asyncio
async def test_parse_maps_only_a_full_emoji_status(
    emoji_status: raw.base.EmojiStatus,
    *,
    expected: str | None,
) -> None:
    # `EmojiStatus._parse()` reads `document_id`, which `emojiStatusEmpty` does not carry.
    user = raw.types.User(
        id=7,
        first_name="User 7",
        usernames=[],
        restriction_reason=[],
        emoji_status=emoji_status,
    )

    parsed = await types.User._parse(None, user)

    assert getattr(parsed.emoji_status, "custom_emoji_id", None) == expected


@pytest.mark.asyncio
async def test_parse_full_without_optional_fields_leaves_them_none() -> None:
    raw_user = raw.types.User(
        id=7,
        first_name="User 7",
        access_hash=0,
    )
    # Every optional field left absent, the way a plain account with no business
    #  profile, birthday or wallpaper comes back.
    full_user = raw.types.UserFull(
        id=7,
        settings=raw.types.PeerSettings(),
        notify_settings=raw.types.PeerNotifySettings(),
        common_chats_count=0,
    )

    user = await types.User._parse_full(
        pyrogram.Client(
            "test",
            api_id=1,
            api_hash="0" * 32,
            in_memory=True,
        ),
        full_user,
        {7: raw_user},
        {},
    )

    fields = (
        "chat_background",
        "business_work_hours",
        "business_location",
        "business_greeting_message",
        "business_away_message",
        "business_intro",
        "birthday",
        "bot_verification",
        "rating",
        "pending_rating",
        "accepted_gift_types",
    )

    assert {field: getattr(user, field) for field in fields} == dict.fromkeys(fields)
