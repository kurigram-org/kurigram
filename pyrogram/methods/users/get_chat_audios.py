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

import pyrogram
from pyrogram import raw, types, utils

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


class GetChatAudios:
    async def get_chat_audios(
        self: pyrogram.Client,
        chat_id: int | str,
        limit: int = 0,
    ) -> AsyncGenerator[types.Audio, None]:
        """Get a user profile audios sequentially.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            limit (``int``, *optional*):
                Limits the number of profile photos to be retrieved.
                By default, no limit is applied and all profile photos are returned.

        Returns:
            ``Generator``: A generator yielding :obj:`~pyrogram.types.Audio` objects.

        Example:
            .. code-block:: python

                async for audio in app.get_chat_audios("me"):
                    print(audio)
        """
        peer_id = await self.resolve_peer(chat_id)

        current = 0
        total = limit or (1 << 31)
        limit = min(100, total)
        offset = 0

        while True:
            r = await self.invoke(
                raw.functions.users.GetSavedMusic(
                    id=utils.get_input_user_or_channel(peer_id),
                    offset=offset,
                    limit=limit,
                    hash=0,
                )
            )

            audios = []

            for doc in r.documents:
                attributes = {type(i): i for i in doc.attributes}

                if raw.types.DocumentAttributeAudio in attributes:
                    audios.append(
                        types.Audio._parse(
                            self,
                            doc,
                            attributes[raw.types.DocumentAttributeAudio],
                            getattr(
                                attributes.get(raw.types.DocumentAttributeFilename, None),
                                "file_name",
                                None,
                            ),
                        )
                    )

            if not audios:
                return

            offset += len(audios)

            for audio in audios:
                yield audio

                current += 1

                if current >= total:
                    return
