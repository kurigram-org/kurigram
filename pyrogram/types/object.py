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

import typing
from datetime import datetime
from enum import Enum
from json import dumps

if typing.TYPE_CHECKING:
    import pyrogram


def _public_attributes(instance: Object) -> dict[str, typing.Any]:
    return {
        attribute: value
        for attribute, value in instance.__dict__.items()
        if not attribute.startswith("_")
    }


class Object:
    """Base class for types such as messages, chats, and users.

    It provides text representations of public attributes and stores the
    :obj:`~pyrogram.Client` instance used by bound methods.
    """

    def __init__(self, client: pyrogram.Client | None = None):
        self._client = client

    def bind(self, client: pyrogram.Client):
        """Bind a Client instance to this and to all nested Kurigram objects.

        Parameters:
            client (:obj:`~pyrogram.Client`):
                The Client instance to bind this object with. Useful to re-enable bound methods after serializing and
                deserializing Kurigram objects with ``repr`` and ``eval``.
        """
        self._client = client

        for i in self.__dict__:
            o = getattr(self, i)

            if isinstance(o, Object):
                o.bind(client)

    @staticmethod
    def default(obj: Object):
        if isinstance(obj, bytes):
            return repr(obj)

        # https://t.me/pyrogramchat/167281
        # Instead of re.Match, which breaks for python <=3.6
        if isinstance(obj, typing.Match):
            return repr(obj)

        if isinstance(obj, Enum):
            return str(obj)

        if isinstance(obj, datetime):
            return str(obj)

        attributes_to_hide = {"raw"}
        attributes_to_mask = {"phone_number"}

        filtered_attributes = {}

        for attr, value in obj.__dict__.items():
            if attr.startswith("_") or attr in attributes_to_hide or value is None:
                continue

            if attr in attributes_to_mask:
                filtered_attributes[attr] = "*" * 9
            else:
                filtered_attributes[attr] = value

        return {"_": obj.__class__.__name__, **filtered_attributes}

    def __str__(self) -> str:
        return dumps(self, indent=4, default=Object.default, ensure_ascii=False)

    def __repr__(self) -> str:
        return "pyrogram.types.{}({})".format(
            self.__class__.__name__,
            ", ".join(
                f"{attr}={repr(getattr(self, attr))}"
                for attr in filter(lambda x: not x.startswith("_"), self.__dict__)
                if getattr(self, attr) is not None
            ),
        )

    def __eq__(self, other: object) -> bool:
        # Comparing attribute values alone makes an attribute-less type equal to anything,
        #  `None` and `42` included; `NotImplemented` leaves the verdict to the other operand.
        if type(other) is not type(self):
            return NotImplemented

        return _public_attributes(self) == _public_attributes(other)

    # Equality is by mutable attribute value (see `__eq__` above), so a stable hash across
    #  the object's lifetime cannot be guaranteed. Declared explicitly rather than relying on
    #  the implicit `__hash__ = None` Python already applies when `__eq__` is defined alone.
    __hash__ = None

    def __setstate__(self, state):
        for attr in state:
            obj = state[attr]

            # Maybe a better alternative would be https://docs.python.org/3/library/inspect.html#inspect.signature
            if isinstance(obj, tuple) and len(obj) == 2 and obj[0] == "dt":
                state[attr] = datetime.fromtimestamp(obj[1])

        self.__dict__ = state

    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop("_client", None)

        for attr in state:
            obj = state[attr]

            if isinstance(obj, datetime):
                state[attr] = ("dt", obj.timestamp())

        return state
