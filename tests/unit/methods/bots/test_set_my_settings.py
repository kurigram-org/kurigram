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

from typing import TYPE_CHECKING

import pytest

from pyrogram import enums, raw

if TYPE_CHECKING:
    from pyrogram import Client

    from .conftest import Capture


async def test_unspecified_settings_are_left_alone(
    client: Client,
    capture: Capture,
) -> None:
    request = await capture(client.set_my_settings())

    assert request == raw.functions.bots.SetBotSettings()


@pytest.mark.parametrize(
    ("keyword", "field"),
    [
        pytest.param("supports_inline_queries", "inline_mode", id="inline-mode"),
        pytest.param("needs_inline_query_location", "inline_geo", id="inline-geo"),
        pytest.param("can_read_all_group_messages", "chat_history", id="chat-history"),
        pytest.param("can_connect_to_business", "business", id="business"),
        pytest.param("can_manage_bots", "can_manage_bots", id="can-manage-bots"),
        pytest.param("supports_guest_queries", "guestchat", id="guestchat"),
        pytest.param("supports_join_request_queries", "guard", id="guard"),
        pytest.param("has_topics_enabled", "forum_view", id="forum-view"),
        pytest.param(
            "allows_users_to_create_topics",
            "forum_can_manage_topics",
            id="forum-can-manage-topics",
        ),
        pytest.param("has_topic_sidebar", "forum_sidebar", id="forum-sidebar"),
        pytest.param("can_communicate_with_bots", "bot_to_bot_communication_mode", id="bot-to-bot"),
    ],
)
@pytest.mark.parametrize(
    "switch",
    [
        pytest.param(True, id="on"),
        pytest.param(False, id="off"),
    ],
)
async def test_each_flag_reaches_only_its_own_request_field(
    client: Client,
    capture: Capture,
    *,
    keyword: str,
    field: str,
    switch: bool,
) -> None:
    request = await capture(client.set_my_settings(**{keyword: switch}))

    assert request == raw.functions.bots.SetBotSettings(**{field: switch})


@pytest.mark.parametrize(
    "switch",
    [
        pytest.param(True, id="on"),
        pytest.param(False, id="off"),
    ],
)
async def test_can_join_groups_is_sent_inverted_as_nochats(
    client: Client,
    capture: Capture,
    *,
    switch: bool,
) -> None:
    request = await capture(client.set_my_settings(can_join_groups=switch))

    assert request == raw.functions.bots.SetBotSettings(nochats=not switch)


async def test_inline_placeholder_and_feedback_denominator_are_sent_as_given(
    client: Client,
    capture: Capture,
) -> None:
    request = await capture(
        client.set_my_settings(
            inline_query_placeholder="Search",
            inline_feedback_share_denominator=10,
        )
    )

    assert request == raw.functions.bots.SetBotSettings(
        inline_placeholder="Search",
        inline_feedback=10,
    )


async def test_for_my_bot_is_resolved_into_the_bot_peer(
    client: Client,
    capture: Capture,
) -> None:
    request = await capture(client.set_my_settings(for_my_bot="helper_bot"))

    # `repr`, since `TLObject.__eq__` reads only the left side's fields, so an
    #  `InputPeerUser` would pass for the `InputUser` the schema asks for.
    assert repr(request) == repr(
        raw.functions.bots.SetBotSettings(
            bot=raw.types.InputUser(
                user_id=1,
                access_hash=1,
            ),
        ),
    )


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        pytest.param(enums.CallbackQueryMode.DEFAULT, "", id="default"),
        pytest.param(enums.CallbackQueryMode.AUTO, "auto", id="auto"),
        pytest.param(enums.CallbackQueryMode.INLINE, "inline", id="inline"),
    ],
)
async def test_callback_query_mode_is_sent_as_the_server_spells_it(
    client: Client,
    capture: Capture,
    *,
    mode: enums.CallbackQueryMode,
    expected: str,
) -> None:
    request = await capture(client.set_my_settings(callback_query_mode=mode))

    assert request == raw.functions.bots.SetBotSettings(callback_mode=expected)


async def test_returns_true_once_the_server_answers_with_the_bot(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def invoke(query: raw.functions.bots.SetBotSettings) -> raw.types.User:
        return raw.types.User(
            id=1,
            first_name="Helper",
            bot=True,
        )

    monkeypatch.setattr(client, "invoke", invoke)

    assert await client.set_my_settings(can_join_groups=True) is True
