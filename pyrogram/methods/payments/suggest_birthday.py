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


class SuggestBirthday:
    async def suggest_birthday(
        self: pyrogram.Client, chat_id: int | str, birthday: types.Birthday
    ) -> bool:
        """Suggests a birthdate to another regular user with common messages and allowing non-paid messages.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For a contact that exists in your Telegram address book you can use his phone number (str).

            birthday (:obj:`~pyrogram.types.Birthday`):
                Birthdate to suggest.

        Returns:
            ``bool``: On success, True is returned.

        Example:
            .. code-block:: python

                await app.suggest_birthday(chat_id=123456, birthday=types.Birthday(day=1, month=1, year=2000))
        """
        await self.invoke(
            raw.functions.users.SuggestBirthday(
                id=utils.get_input_user_or_channel(await self.resolve_peer(chat_id)),
                birthday=birthday.write(),
            )
        )

        return True
