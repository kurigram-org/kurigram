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

from .account import Account
from .advanced import Advanced
from .auth import Auth
from .bots import Bots
from .business import Business
from .chats import Chats
from .contacts import Contacts
from .decorators import Decorators
from .folders import Folders
from .invite_links import InviteLinks
from .messages import Messages
from .newsfeed import Newsfeed
from .password import Password
from .payments import Payments
from .phone import Phone
from .premium import Premium
from .stickers import Stickers
from .stories import Stories
from .users import Users
from .utilities import Utilities
from .wallet import Wallet


class Methods(
    Account,
    Advanced,
    Auth,
    Bots,
    Business,
    Chats,
    Contacts,
    Decorators,
    Folders,
    InviteLinks,
    Messages,
    Newsfeed,
    Password,
    Payments,
    Phone,
    Premium,
    Stickers,
    Stories,
    Users,
    Utilities,
    Wallet,
):
    pass
