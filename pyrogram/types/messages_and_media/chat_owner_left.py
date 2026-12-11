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
from pyrogram import raw, types

from ..object import Object


class ChatOwnerLeft(Object):
    """Describes a service message about the chat owner leaving the chat.

    Parameters:
        new_owner (:obj:`~pyrogram.types.User`, *optional*):
            The user which will be the new owner of the chat if the previous owner does not return to the chat.
    """

    def __init__(self, *, new_owner: types.User | None = None):
        super().__init__()

        self.new_owner = new_owner

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        action: raw.types.MessageActionNewCreatorPending,
        users: dict[int, raw.base.User],
    ) -> ChatOwnerLeft:
        if isinstance(action, raw.types.MessageActionNewCreatorPending):
            raw_new_owner = users.get(action.new_creator_id)

            return ChatOwnerLeft(
                new_owner=await types.User._parse(client, raw_new_owner)
                if raw_new_owner is not None
                else None
            )
