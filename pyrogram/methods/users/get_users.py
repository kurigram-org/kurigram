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

import asyncio
from typing import TYPE_CHECKING, overload

import pyrogram
from pyrogram import raw, types

if TYPE_CHECKING:
    from collections.abc import Iterable


class GetUsers:
    # `str` is itself an iterable of `str`, so a username matches both overloads.
    #  The single-user one comes first, resolving it the way the body does.
    @overload
    async def get_users(  # type: ignore[overload-overlap]
        self: pyrogram.Client, user_ids: int | str
    ) -> types.User | None: ...

    @overload
    async def get_users(
        self: pyrogram.Client, user_ids: Iterable[int | str]
    ) -> list[types.User]: ...

    async def get_users(
        self: pyrogram.Client, user_ids: int | str | Iterable[int | str]
    ) -> types.User | list[types.User] | None:
        """Get information about a user.
        You can retrieve up to 200 users at once.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            user_ids (``int`` | ``str`` | Iterable of ``int`` or ``str``):
                A list of User identifiers (id or username) or a single user id/username.
                For a contact that exists in your Telegram address book you can use his phone number (str).

        Returns:
            :obj:`~pyrogram.types.User` | List of :obj:`~pyrogram.types.User` | ``None``: In case *user_ids* was not a
            list, a single user is returned, otherwise a list of users is returned. Telegram answers with nothing,
            or with an empty user, for a known identifier that belongs to no user (a channel, a chat, or a peer
            this account cannot see), in which case ``None`` is returned for a single identifier and the list
            simply leaves that identifier out. Use :meth:`~pyrogram.Client.get_user` to be told which one is
            missing. An identifier this session has never met raises instead, see below, and takes the rest of a
            list down with it. A deleted account is still a user, and comes back with ``is_deleted`` set.

        Raises:
            PeerIdInvalid: In case an identifier can't be resolved, such as an id this session has never met.
                The identifier is on the error's ``value``.
            UsernameNotOccupied: In case an identifier is a username nobody has.
            PhoneNotOccupied: In case an identifier is a phone number nobody has.

        Example:
            .. code-block:: python

                # Get information about one user
                await app.get_users("me")

                # Get information about multiple users at once
                await app.get_users([user_id1, user_id2, user_id3])
        """

        is_iterable = not isinstance(user_ids, (int, str))
        user_ids = list(user_ids) if is_iterable else [user_ids]
        user_ids = await asyncio.gather(*[self.resolve_peer(i) for i in user_ids])

        r = await self.invoke(raw.functions.users.GetUsers(id=user_ids))

        users = types.List()

        for i in r:
            user = await types.User._parse(self, i)

            # `User._parse()` gives `None` back for a `userEmpty`, which is what an identifier that
            #  belongs to no user comes back as. A list holding it holds a hole nobody can iterate
            #  past, and the identifiers Telegram omits entirely are already absent from it.
            if user is not None:
                users.append(user)

        return users if is_iterable else users[0] if users else None
