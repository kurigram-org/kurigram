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

from json import dumps
from typing import TYPE_CHECKING, Any, Generic, TypeVar, cast

from ..all import objects

if TYPE_CHECKING:
    from io import BytesIO

ReturnType = TypeVar("ReturnType")


class TLObject(Generic[ReturnType]):
    __slots__: list[str] = []

    QUALNAME = "Base"

    # `b` is positional-only so subclasses may keep their own parameter names;
    #  no call site passes it by keyword.
    @classmethod
    def read(cls, b: BytesIO, /, *args: Any) -> Any:
        return cast("TLObject", objects[int.from_bytes(b.read(4), "little")]).read(b, *args)

    def write(self, *args: Any) -> bytes:
        raise NotImplementedError

    @staticmethod
    def default(obj: TLObject) -> str | dict[str, str]:
        if isinstance(obj, bytes):
            return repr(obj)

        attributes_to_mask = {"code", "phone", "token", "autologin_token", "logout_tokens"}

        filtered_attributes = {}

        for attr in obj.__slots__:
            value = getattr(obj, attr)

            if value is None:
                continue

            if attr in attributes_to_mask:
                filtered_attributes[attr] = "*" * 9
            else:
                filtered_attributes[attr] = value

        return {"_": obj.QUALNAME, **filtered_attributes}

    def __str__(self) -> str:
        return dumps(self, indent=4, default=TLObject.default, ensure_ascii=False)

    def __repr__(self) -> str:
        if not hasattr(self, "QUALNAME"):
            return repr(self)

        return "pyrogram.raw.{}({})".format(
            self.QUALNAME,
            ", ".join(
                f"{attr}={repr(getattr(self, attr))}"
                for attr in self.__slots__
                if getattr(self, attr) is not None
            ),
        )

    # `other` is positional-only to match `bytes.__eq__`/`list.__eq__`, which the
    #  primitives multiply inherit alongside this class.
    def __eq__(self, other: object, /) -> bool:
        for attr in self.__slots__:
            try:
                if getattr(self, attr) != getattr(other, attr):
                    return False
            except AttributeError:
                return False

        return True

    # Equality is by mutable attribute value (see `__eq__` above), so a stable hash across
    #  the object's lifetime cannot be guaranteed. Declared explicitly rather than relying on
    #  the implicit `__hash__ = None` Python already applies when `__eq__` is defined alone.
    __hash__ = None

    def __len__(self) -> int:
        return len(self.write())

    def __call__(self, *args: Any, **kwargs: Any) -> ReturnType:
        raise NotImplementedError
