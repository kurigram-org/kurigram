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

"""Raw users, groups and channels for tests that feed a parser what Telegram answers."""

from __future__ import annotations as _annotations

from pyrogram import raw


def raw_user(
    user_id: int,
    *,
    is_self: bool | None = None,
) -> raw.types.User:
    # `usernames` and `restriction_reason` are `flags.N?Vector<...>`, and the generated `read()`
    #  gives an absent vector back as `[]`. The parsers iterate both without guarding, so a
    #  hand-built `raw.types.User` has to spell out what the wire implies.
    return raw.types.User(
        id=user_id,
        first_name=f"User {user_id}",
        is_self=is_self,
        usernames=[],
        restriction_reason=[],
    )


def raw_group(group_id: int) -> raw.types.Chat:
    return raw.types.Chat(
        id=group_id,
        title=f"Group {group_id}",
        photo=None,
        participants_count=2,
        date=0,
        version=1,
    )


def raw_channel(channel_id: int) -> raw.types.Channel:
    return raw.types.Channel(
        id=channel_id,
        title=f"Channel {channel_id}",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        usernames=[],
        restriction_reason=[],
    )
