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

from typing import cast

import pytest

import pyrogram
from pyrogram import raw
from pyrogram.methods.users.get_users import GetUsers


class Answerer(GetUsers):
    """A client that answers `users.GetUsers` with a fixed vector and resolves any peer."""

    def __init__(self, answer: list[raw.base.User]) -> None:
        self.answer = answer

    async def resolve_peer(self, peer_id: int | str) -> raw.types.InputUser:
        return raw.types.InputUser(user_id=1, access_hash=0)

    async def invoke(self, query: raw.core.TLObject) -> list[raw.base.User]:
        return self.answer


def answerer(answer: list[raw.base.User]) -> pyrogram.Client:
    # `Answerer` subclasses only the mixin, and the `get_users` overloads pin
    #  `self: pyrogram.Client`.
    return cast("pyrogram.Client", Answerer(answer))


def a_user(user_id: int) -> raw.types.User:
    # `usernames` and `restriction_reason` are `flags.N?Vector<...>`, and the generated `read()`
    #  gives an absent vector back as `[]`. `User._parse()` iterates both without guarding, so a
    #  hand-built `raw.types.User` has to spell out what the wire implies.
    return raw.types.User(
        id=user_id, first_name=f"User {user_id}", usernames=[], restriction_reason=[]
    )


@pytest.mark.asyncio
async def test_a_single_identifier_that_is_no_user_gives_nothing_back() -> None:
    # Telegram answers with an empty vector for an id that belongs to a channel, a chat or a
    #  peer this account cannot see. Indexing into it raised `IndexError` out of the method body.
    assert await answerer([]).get_users("a_channel_username") is None


@pytest.mark.asyncio
async def test_a_single_identifier_still_gives_its_user_back() -> None:
    user = await answerer([a_user(42)]).get_users(42)

    assert user.id == 42


@pytest.mark.asyncio
async def test_a_list_of_identifiers_that_are_no_users_gives_an_empty_list() -> None:
    users = await answerer([]).get_users(["a_channel_username"])

    assert users == []


@pytest.mark.asyncio
async def test_a_list_keeps_only_the_users_telegram_answered_with() -> None:
    users = await answerer([a_user(1), a_user(2)]).get_users([1, 2, 3])

    assert [user.id for user in users] == [1, 2]


@pytest.mark.asyncio
async def test_an_id_no_account_has_arrives_as_nothing() -> None:
    # `userEmpty` is what the server sends for an id no account has; `User._parse()` turns it
    #  into `None`, and that is what the single-identifier path has always returned. A deleted
    #  account is not this, see `test_a_deleted_account_is_still_a_user`.
    #  https://core.telegram.org/constructor/userEmpty
    assert await answerer([raw.types.UserEmpty(id=42)]).get_users(42) is None


@pytest.mark.asyncio
async def test_a_list_leaves_out_the_ids_no_account_has() -> None:
    # A `userEmpty` in the middle of the vector used to become a `None` element, which is a hole
    #  no caller can iterate past. The identifiers Telegram omits entirely are already absent
    #  from the list, so dropping these restores that invariant rather than inventing a second.
    users = await answerer([a_user(1), raw.types.UserEmpty(id=2), a_user(3)]).get_users([1, 2, 3])

    assert [user.id for user in users] == [1, 3]


@pytest.mark.asyncio
async def test_a_deleted_account_is_still_a_user() -> None:
    # Telegram sends a deleted account as a `user` with `deleted` set, not as a `userEmpty`, so
    #  it is not one of the identifiers that answer `None`: `get_user()` hands it back too.
    #  https://core.telegram.org/constructor/user
    deleted = raw.types.User(
        id=42,
        deleted=True,
        usernames=[],
        restriction_reason=[],
    )

    user = await answerer([deleted]).get_users(42)

    assert user.id == 42
    assert user.is_deleted is True
