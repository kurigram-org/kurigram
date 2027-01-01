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

import pyrogram
from pyrogram import raw, types, utils

from ..object import Object


class FoundContacts(Object):
    """Chats found by name substring and auxiliary data.

    Parameters:
        my_results (List of :obj:`~pyrogram.types.Chat`, *optional*):
            Personalized results.

        global_results (List of :obj:`~pyrogram.types.Chat`, *optional*):
            List of found chats in global search.
    """

    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        my_results: list[types.Chat] | None = None,
        global_results: list[types.Chat] | None = None,
    ):
        super().__init__(client)

        self.my_results = my_results
        self.global_results = global_results

    @staticmethod
    async def _parse(client, found: raw.types.contacts.Found) -> FoundContacts:
        users = {u.id: u for u in found.users}
        chats = {c.id: c for c in found.chats}

        my_results = await types.Chat._parse_chats(
            client,
            [
                users.get(peer_id) or chats.get(peer_id)
                for peer_id in map(utils.get_raw_peer_id, found.my_results)
            ],
        )

        global_results = await types.Chat._parse_chats(
            client,
            [
                users.get(peer_id) or chats.get(peer_id)
                for peer_id in map(utils.get_raw_peer_id, found.results)
            ],
        )

        return FoundContacts(
            my_results=my_results or None,
            global_results=global_results or None,
            client=client,
        )
