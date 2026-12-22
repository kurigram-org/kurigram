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

from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import raw

if TYPE_CHECKING:
    from ..conftest import AnsweringClient

_KEPT_ID: Final[int] = 5
_LISTED_ID: Final[int] = 6
_KEPT_CONTACT: Final[raw.types.User] = raw.types.User(
    id=_KEPT_ID,
    first_name="Contact 5",
    access_hash=0,
)


def _deleted(users: list[raw.base.User]) -> raw.types.Updates:
    """Telegram's answer to `contacts.DeleteContacts` once something changed."""
    return raw.types.Updates(
        updates=[
            raw.types.UpdatePeerSettings(
                peer=raw.types.PeerUser(user_id=_LISTED_ID),
                settings=raw.types.PeerSettings(),
            ),
        ],
        users=users,
        chats=[],
        date=0,
        seq=0,
    )


@pytest.mark.parametrize(
    ("listed_contact", "expected_ids"),
    [
        pytest.param(raw.types.UserEmpty(id=_LISTED_ID), [_KEPT_ID], id="user-empty"),
        pytest.param(
            raw.types.User(
                id=_LISTED_ID,
                first_name="Contact 6",
                access_hash=0,
            ),
            [_KEPT_ID, _LISTED_ID],
            id="user",
        ),
    ],
)
async def test_deleting_a_list_leaves_out_a_contact_answered_as_user_empty(
    answering_client: AnsweringClient,
    listed_contact: raw.base.User,
    *,
    expected_ids: list[int],
) -> None:
    client = answering_client(_deleted([_KEPT_CONTACT, listed_contact]))

    deleted = await client.delete_contacts([_KEPT_ID, _LISTED_ID])

    assert [contact.id for contact in deleted or []] == expected_ids


@pytest.mark.parametrize(
    ("listed_contact", "expected_id"),
    [
        pytest.param(raw.types.UserEmpty(id=_LISTED_ID), None, id="user-empty"),
        pytest.param(
            raw.types.User(
                id=_LISTED_ID,
                first_name="Contact 6",
                access_hash=0,
            ),
            _LISTED_ID,
            id="user",
        ),
    ],
)
async def test_deleting_one_contact_answered_only_as_user_empty_gives_none(
    answering_client: AnsweringClient,
    listed_contact: raw.base.User,
    *,
    expected_id: int | None,
) -> None:
    client = answering_client(_deleted([listed_contact]))

    deleted = await client.delete_contacts(_LISTED_ID)

    assert (deleted.id if deleted else None) == expected_id
