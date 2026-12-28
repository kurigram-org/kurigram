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
from pyrogram import Client, enums, raw, types
from pyrogram.errors import EmptyObjectError
from pyrogram.types.user_and_chats.user import Link, User

_URL: Final[str] = "https://example.com"
_TEXT: Final[str] = "label"
_STYLE: Final[enums.ParseMode] = enums.ParseMode.HTML
_LINK: Final[Link] = Link(_URL, _TEXT, _STYLE)
_NAMED_ID: Final[int] = 5
_OTHER_ID: Final[int] = 6

# Protocol 0 and 1 refuse any `__slots__` class that does not define `__getstate__` of its
#  own, `Str` included, so they are not `Link`'s to fix. The default protocol is 5.
#  https://github.com/python/cpython/blob/323c59a5e348347be2ce2b7ea55fcb30bf68b2d3/Lib/copyreg.py#L91-L94
_PICKLE_PROTOCOLS: Final[tuple[int, ...]] = tuple(range(2, pickle.HIGHEST_PROTOCOL + 1))


class Copier(Protocol):
    def __call__(self, link: Link, /) -> Link: ...


class NamedUserParser(Protocol):
    """Parses an object naming `_NAMED_ID` against `users` and returns the user it names."""

    async def __call__(
        self,
        client: pyrogram.Client,
        users: dict[int, raw.base.User],
        /,
    ) -> types.User | None: ...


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


async def _chat_joiner_user(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User:
    joiner = raw.types.ChatInviteImporter(
        user_id=_NAMED_ID,
        date=1,
    )

    return (await types.ChatJoiner._parse(client, joiner, users)).user


async def _chat_joiner_approver(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User | None:
    joiner = raw.types.ChatInviteImporter(
        user_id=_OTHER_ID,
        date=1,
        approved_by=_NAMED_ID,
    )

    return (await types.ChatJoiner._parse(client, joiner, users)).approved_by


async def _invite_link_admin(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User:
    admin = raw.types.ChatAdminWithInvites(
        admin_id=_NAMED_ID,
        invites_count=0,
        revoked_invites_count=0,
    )

    return (await types.ChatAdminWithInviteLinks._parse(client, admin, users)).admin


async def _member_with_a_changed_tag(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User | None:
    event = raw.types.ChannelAdminLogEvent(
        id=1,
        date=0,
        user_id=_OTHER_ID,
        action=raw.types.ChannelAdminLogEventActionParticipantEditRank(
            user_id=_NAMED_ID,
            prev_rank="",
            new_rank="tag",
        ),
    )

    parsed = await types.ChatEvent._parse(client, event, users, {})

    return parsed.member_tag_changed.user if parsed.member_tag_changed else None


async def _guard_bot(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User | None:
    # Telegram answers this one with a list of users, not a map.
    result = raw.types.messages.ChatInviteJoinResultWebView(
        bot_id=_NAMED_ID,
        query_id=1,
        users=list(users.values()),
    )

    parsed = await types.ChatJoinResult._parse(client, result)

    return getattr(parsed, "bot", None)


async def _business_recipient(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User | None:
    recipients = raw.types.BusinessRecipients(users=[_NAMED_ID])

    parsed = await types.BusinessRecipients._parse(client, recipients, users)

    return parsed.users[0] if parsed.users else None


async def _high_score_user(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User:
    score = raw.types.HighScore(
        pos=1,
        user_id=_NAMED_ID,
        score=10,
    )

    return (await types.GameHighScore._parse(client, score, users)).user


async def _game_score_service_user(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User:
    service = raw.types.MessageService(
        id=1,
        peer_id=raw.types.PeerUser(user_id=_OTHER_ID),
        from_id=raw.types.PeerUser(user_id=_NAMED_ID),
        date=1,
        action=raw.types.MessageActionGameScore(
            game_id=1,
            score=10,
        ),
    )

    return (await types.GameHighScore._parse_action(client, service, users)).user


async def _story_viewer(
    client: pyrogram.Client,
    users: dict[int, raw.base.User],
    /,
) -> types.User:
    view = raw.types.StoryView(
        user_id=_NAMED_ID,
        date=1,
    )

    return (await types.StoryView._parse(client, view, users)).from_user


@pytest.mark.parametrize(
    "parse_named_user",
    [
        pytest.param(_chat_joiner_user, id="chat-joiner"),
        pytest.param(_chat_joiner_approver, id="chat-joiner-approver"),
        pytest.param(_invite_link_admin, id="invite-link-admin"),
        pytest.param(_member_with_a_changed_tag, id="chat-event-member-tag"),
        pytest.param(_guard_bot, id="chat-join-guard-bot"),
        pytest.param(_business_recipient, id="business-recipient"),
        pytest.param(_high_score_user, id="game-high-score"),
        pytest.param(_game_score_service_user, id="game-score-service"),
        pytest.param(_story_viewer, id="story-view"),
    ],
)
@pytest.mark.parametrize(
    ("named_user", "expected_first_name"),
    [
        pytest.param(None, None, id="missing"),
        pytest.param(raw.types.UserEmpty(id=_NAMED_ID), None, id="user-empty"),
        pytest.param(
            raw.types.User(
                id=_NAMED_ID,
                first_name="Named",
                access_hash=0,
            ),
            "Named",
            id="user",
        ),
    ],
)
async def test_a_user_telegram_left_out_of_users_comes_back_with_only_its_id(
    parse_named_user: NamedUserParser,
    named_user: raw.base.User | None,
    *,
    expected_first_name: str | None,
) -> None:
    # Every method-side parser here names its user by id; `users` may lack it or hold
    #  `userEmpty`, and the parser must still give that id rather than fail the whole call.
    users: dict[int, raw.base.User] = {
        _OTHER_ID: raw.types.User(
            id=_OTHER_ID,
            first_name="Other",
            access_hash=0,
        ),
    }

    if named_user is not None:
        users[_NAMED_ID] = named_user

    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    user = await parse_named_user(client, users)

    assert user is not None
    assert (user.id, user.first_name) == (_NAMED_ID, expected_first_name)


@pytest.mark.parametrize(
    ("bot", "nochats", "expected"),
    [
        pytest.param(True, False, True, id="bot-allows-groups"),
        pytest.param(True, True, False, id="bot-refuses-groups"),
        pytest.param(False, False, None, id="not-a-bot"),
    ],
)
async def test_can_join_groups_is_the_inverse_of_bot_nochats(
    bot: bool,
    nochats: bool,
    expected: bool | None,
) -> None:
    raw_user = raw.types.User(
        id=1,
        first_name="x",
        bot=bot,
        bot_nochats=nochats,
    )

    user = await User._parse(Client("test", in_memory=True), raw_user)

    assert user.can_join_groups is expected


@pytest.mark.parametrize(
    "bot_forum_sidebar",
    [
        pytest.param(True, id="sidebar"),
        pytest.param(False, id="no-sidebar"),
    ],
)
async def test_has_topic_sidebar_reads_the_forum_sidebar_flag(*, bot_forum_sidebar: bool) -> None:
    raw_user = raw.types.User(
        id=1,
        first_name="Helper",
        bot=True,
        bot_forum_sidebar=bot_forum_sidebar,
    )

    user = await types.User._parse(None, raw_user)

    assert user.has_topic_sidebar is bot_forum_sidebar
