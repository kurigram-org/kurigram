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

from enum import auto

from .auto_name import AutoName


class PhoneNumberCodeType(AutoName):
    """Describes type of the request for which a code is sent to a phone number"""

    AUTHENTICATION = auto()
    "Default authentication process."

    CHANGE = auto()
    "Checks ownership of a new phone number to change the user's authentication phone number. For official Android and iOS applications only."

    VERIFY = auto()
    "Verifies ownership of a phone number to be added to the user's Telegram Passport."
