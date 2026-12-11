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

from pyrogram import raw, types

from ..object import Object
from ..update import Update


class PurchasedPaidMedia(Object, Update):
    """This object represents information about purchased paid media.

    Parameters:
        from_user (:obj:`~pyrogram.types.User`, *optional*):
            User who bought the paid media.

        payload (``str``):
            Bot-defined invoice payload, 1-128 bytes. This will not be displayed to the user, use for your internal processes.
    """

    def __init__(
        self,
        from_user: types.User | None,
        payload: str,
    ) -> None:
        super().__init__()

        self.from_user = from_user
        self.payload = payload

    @staticmethod
    async def _parse(
        client, purchased_media: raw.types.UpdateBotPurchasedPaidMedia, users
    ) -> PurchasedPaidMedia:
        raw_from_user = users.get(purchased_media.user_id)

        return PurchasedPaidMedia(
            from_user=await types.User._parse(client, raw_from_user)
            if raw_from_user is not None
            else None,
            payload=purchased_media.payload,
        )
