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

import asyncio
import logging
import signal
from contextlib import suppress
from signal import getsignal, signal as set_signal

log = logging.getLogger(__name__)


async def idle():
    """Block the main script execution until a signal is received.

    This function will run indefinitely in order to block the main script execution and prevent it from
    exiting while having client(s) that are still running in the background.

    It is useful for event-driven application only, that are, applications which react upon incoming Telegram
    updates through handlers, rather than executing a set of methods sequentially.

    Once a signal is received (e.g.: from CTRL+C) the function will terminate and your main script will continue.
    Don't forget to call :meth:`~pyrogram.Client.stop` for each running client before the script ends.

    Example:
        .. code-block:: python

            import asyncio
            from pyrogram import Client, idle


            async def main():
                apps = [
                    Client("account1"),
                    Client("account2"),
                    Client("account3")
                ]

                ...  # Set up handlers

                for app in apps:
                    await app.start()

                await idle()

                for app in apps:
                    await app.stop()


            asyncio.run(main())
    """
    loop = asyncio.get_running_loop()
    stopped = asyncio.Event()

    def signal_handler(signum, __):
        log.info("Stop signal received (%s). Exiting...", signal.Signals(signum).name)
        loop.call_soon_threadsafe(stopped.set)

    replaced = {}
    try:
        for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGABRT):
            previous = getsignal(signum)
            if previous is None:
                # Python cannot restore a handler installed by native code.
                continue
            set_signal(signum, signal_handler)
            replaced[signum] = previous

        with suppress(asyncio.CancelledError):
            await stopped.wait()
    finally:
        # Restore the previous handlers before the caller can close the loop.
        # Otherwise a later signal would schedule a callback on a closed loop.
        for signum, handler in replaced.items():
            set_signal(signum, handler)
