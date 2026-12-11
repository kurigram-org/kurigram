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
    "switch",
    [
        pytest.param(True, id="on"),
        pytest.param(False, id="off"),
    ],
)
async def test_every_setting_reaches_its_own_request_field(
    client: Client,
    capture: Capture,
    *,
    switch: bool,
) -> None:
    # Every flag but the first takes the opposite value, so a field read from its neighbour differs.
    request = await capture(
        client.set_my_settings(
            supports_inline_queries=switch,
            inline_query_placeholder="Search",
            needs_inline_query_location=not switch,
            inline_feedback_share_denominator=10,
            can_join_groups=switch,
            can_read_all_group_messages=not switch,
            can_connect_to_business=switch,
            can_manage_bots=not switch,
            supports_guest_queries=switch,
            supports_join_request_queries=not switch,
            has_topics_enabled=switch,
            allows_users_to_create_topics=not switch,
            has_topic_sidebar=switch,
            can_communicate_with_bots=not switch,
            callback_query_mode=enums.CallbackQueryMode.INLINE,
            for_my_bot="helper_bot",
        )
    )

    assert request == raw.functions.bots.SetBotSettings(
        bot=raw.types.InputPeerUser(
            user_id=1,
            access_hash=1,
        ),
        inline_mode=switch,
        inline_placeholder="Search",
        inline_geo=not switch,
        inline_feedback=10,
        nochats=not switch,
        chat_history=not switch,
        business=switch,
        can_manage_bots=not switch,
        guestchat=switch,
        guard=not switch,
        forum_view=switch,
        forum_can_manage_topics=not switch,
        forum_sidebar=switch,
        bot_to_bot_communication_mode=not switch,
        callback_mode="inline",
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
