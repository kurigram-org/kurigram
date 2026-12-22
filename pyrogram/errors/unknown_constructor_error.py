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

if TYPE_CHECKING:
    from collections.abc import Sequence


class UnknownConstructorError(ValueError):
    """Raised when the server sends a TL constructor this layer has no type for."""

    def __init__(
        self,
        constructor_id: int,
        *,
        request_ids: list[int],
    ) -> None:
        super().__init__(f"The server sent an unknown constructor: {hex(constructor_id)}")

        self._request_ids = request_ids

    @property
    def request_ids(self) -> Sequence[int]:
        """The requests this packet answered, whose answers are lost with it."""
        return self._request_ids
