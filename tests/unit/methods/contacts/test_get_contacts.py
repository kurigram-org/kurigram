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

from pyrogram import raw

if TYPE_CHECKING:
    from ..conftest import AnsweringClient


@pytest.mark.parametrize(
    ("listed_contact", "expected_ids"),
    [
        pytest.param(raw.types.UserEmpty(id=6), [5], id="user-empty"),
        pytest.param(
            raw.types.User(
                id=6,
                first_name="Contact 6",
                access_hash=0,
            ),
            [5, 6],
            id="user",
        ),
    ],
)
async def test_a_contact_answered_as_user_empty_is_left_out(
    answering_client: AnsweringClient,
    listed_contact: raw.base.User,
    *,
    expected_ids: list[int],
) -> None:
    client = answering_client(
        raw.types.contacts.Contacts(
            contacts=[],
            saved_count=0,
            users=[
                raw.types.User(
                    id=5,
                    first_name="Contact 5",
                    access_hash=0,
                ),
                listed_contact,
            ],
        )
    )

    contacts = await client.get_contacts()

    assert [contact.id for contact in contacts] == expected_ids
