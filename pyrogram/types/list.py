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

from .object import Object


class List(list):
    """A Python list with text formatting.

    It supports the usual list operations. Calling ``str()`` on it formats its
    contents as indented JSON, including any Kurigram objects it contains.
    """

    __slots__ = []

    def __str__(self):
        # noinspection PyCallByClass
        return Object.__str__(self)

    def __repr__(self) -> str:
        # `Object.__repr__` reads `__dict__`, which only an `Object` has, so it raised
        #  `AttributeError` on a list of ids or of nested `List`s. Every `Object` inherits
        #  that same `__repr__` and none overrides it, so `repr` reaches it anyway.
        return f"pyrogram.types.List([{','.join(repr(item) for item in self)}])"
