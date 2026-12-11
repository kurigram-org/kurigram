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

import logging
from struct import pack, unpack
from typing import TYPE_CHECKING

from pyrogram.connection.transport.tcp.tcp import TCP

if TYPE_CHECKING:
    from pyrogram.connection.proxy import Proxy

log = logging.getLogger(__name__)


class TCPIntermediate(TCP):
    def __init__(
        self,
        ipv6: bool,
        proxy: Proxy | None = None,
        crypto_executor_workers: int = 1,
        dc_id: int | None = None,
    ) -> None:
        super().__init__(ipv6, proxy, crypto_executor_workers, dc_id=dc_id)

    async def connect(self, address: tuple[str, int]) -> None:
        self.marker_event.clear()
        await super().connect(address)
        await super().send(b"\xee" * 4, wait_for_marker=False)
        self.marker_event.set()

    async def send(self, data: bytes, wait_for_marker: bool = True) -> None:
        await super().send(pack("<i", len(data)) + data, wait_for_marker)

    async def recv(self, length: int = 0) -> bytes | None:
        length = await super().recv(4)

        if length is None:
            return None

        return await super().recv(unpack("<i", length)[0])
