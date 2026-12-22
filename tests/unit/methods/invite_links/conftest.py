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
"""The invites Telegram may answer an invite link method with."""

from __future__ import annotations as _annotations

from dataclasses import dataclass

import pytest

from pyrogram import raw


@dataclass(frozen=True, kw_only=True)
class InviteCase:
    """An invite Telegram may answer with, and the link the method returns for it."""

    invite: raw.base.ExportedChatInvite
    expected_link: str | None


@pytest.fixture(
    params=[
        pytest.param(
            InviteCase(
                invite=raw.types.ChatInviteExported(
                    link="https://t.me/+link",
                    admin_id=1,
                    date=1,
                ),
                expected_link="https://t.me/+link",
            ),
            id="exported",
        ),
        # Telegram's answer for a link that only takes join requests, with no link in it.
        pytest.param(
            InviteCase(
                invite=raw.types.ChatInvitePublicJoinRequests(),
                expected_link=None,
            ),
            id="public-join-requests",
        ),
    ],
)
def invite_case(request: pytest.FixtureRequest) -> InviteCase:
    return request.param
