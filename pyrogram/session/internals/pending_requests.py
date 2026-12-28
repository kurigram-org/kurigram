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

import asyncio
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator


class PendingRequests(Mapping[int, "asyncio.Future[Any]"]):
    """The answer each sent request still waits for, by its msg id."""

    def __init__(self) -> None:
        self._futures: dict[int, asyncio.Future[Any]] = {}

    def __getitem__(self, msg_id: int) -> asyncio.Future[Any]:
        return self._futures[msg_id]

    def __iter__(self) -> Iterator[int]:
        return iter(self._futures)

    def __len__(self) -> int:
        return len(self._futures)

    def add(self, msg_id: int) -> asyncio.Future[Any]:
        future = asyncio.get_running_loop().create_future()
        self._futures[msg_id] = future
        return future

    def resolve(
        self,
        msg_id: int,
        *,
        answer: Any,
    ) -> None:
        future = self._futures.get(msg_id)

        # A request can be answered twice, and a waiter can stop before its answer arrives.
        if future is not None and not future.done():
            future.set_result(answer)

    def fail(
        self,
        msg_id: int,
        *,
        error: Exception,
    ) -> None:
        future = self._futures.get(msg_id)

        if future is not None and not future.done():
            future.set_exception(error)

    def fail_all(
        self,
        error_type: type[Exception],
        *,
        message: str,
    ) -> None:
        for future in self._futures.values():
            if not future.done():
                future.set_exception(error_type(message))

        self._futures.clear()

    @staticmethod
    async def wait(
        future: asyncio.Future[Any],
        *,
        timeout: float,
    ) -> Any:
        try:
            return await asyncio.wait_for(future, timeout)
        # Python 3.10's `asyncio.TimeoutError` is no `OSError`, so `Session.invoke` would not
        #  retry it: `python3.10 -c 'import asyncio; print(issubclass(asyncio.TimeoutError, OSError))'`
        #  prints `False`. An error `fail_all` set leaves the future uncancelled and passes through.
        except asyncio.TimeoutError:
            if future.cancelled():
                raise TimeoutError("Request timed out") from None

            raise

    def discard(
        self,
        msg_id: int,
        *,
        future: asyncio.Future[Any],
    ) -> None:
        self._futures.pop(msg_id, None)

        # A caller cancelled before the request went out leaves its future pending.
        if not future.done():
            future.cancel()
        # Read so asyncio does not log "exception was never retrieved" for an error
        #  `fail_all` set while the send itself was failing.
        elif not future.cancelled():
            future.exception()
