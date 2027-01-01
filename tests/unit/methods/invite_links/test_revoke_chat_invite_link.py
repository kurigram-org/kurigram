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

from pyrogram import raw

if TYPE_CHECKING:
    from ..conftest import AnsweringClient
    from .conftest import InviteCase


async def test_only_an_exported_invite_gives_a_link(
    answering_client: AnsweringClient,
    invite_case: InviteCase,
) -> None:
    # `messages.editExportedChatInvite` answers `chatInvitePublicJoinRequests` too, which has
    #  no link for `ChatInviteLink._parse` to read.
    client = answering_client(
        raw.types.messages.ExportedChatInvite(
            invite=invite_case.invite,
            users=[],
        )
    )

    link = await client.revoke_chat_invite_link(
        chat_id=-1001,
        invite_link="https://t.me/+link",
    )

    assert (link.invite_link if link else None) == invite_case.expected_link
