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

from ..object import Object

if TYPE_CHECKING:
    import pyrogram


class InputCredentials(Object):
    """Contains information about the payment method chosen by the user.

    It should be one of:

    - :obj:`~pyrogram.types.InputCredentialsApplePay`
    - :obj:`~pyrogram.types.InputCredentialsGooglePay`
    - :obj:`~pyrogram.types.InputCredentialsNew`
    - :obj:`~pyrogram.types.InputCredentialsSaved`
    """

    def __init__(self):
        super().__init__()

    async def write(self, client: pyrogram.Client):
        raise NotImplementedError
