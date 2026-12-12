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
import bisect
import logging
import os
import time
from enum import Enum, auto
from hashlib import sha1
from io import BytesIO
from typing import TYPE_CHECKING, Any, Final

import pyrogram
from pyrogram import raw, utils
from pyrogram.connection.proxy import client_proxy_address
from pyrogram.crypto import mtproto
from pyrogram.errors import (
    AuthKeyDuplicated,
    BadMsgNotification,
    FloodPremiumWait,
    FloodWait,
    InternalServerError,
    RPCError,
    SecurityCheckMismatch,
    ServiceUnavailable,
    Unauthorized,
)
from pyrogram.raw.all import layer
from pyrogram.raw.core import FutureSalt, FutureSalts, Int, MsgContainer, TLObject

from .internals import MsgFactory

if TYPE_CHECKING:
    from collections.abc import Coroutine

    from pyrogram.connection import Connection

log = logging.getLogger(__name__)

_AUTH_KEY_NOT_FOUND_MESSAGE: Final = (
    "Auth key not found in the system. Try again or delete your session file "
    "and log in again with your phone number or bot token."
)
_TRANSPORT_ERRORS: Final[dict[int, str]] = {
    404: _AUTH_KEY_NOT_FOUND_MESSAGE,
    429: "Transport flood. Please slow down your requests.",
    444: "Invalid data center. Please check your configuration.",
}


class SessionState(Enum):
    STARTING = auto()
    STARTED = auto()
    STOPPING = auto()
    STOPPED = auto()


class TransportError(Exception):
    pass


class AuthKeyNotFound(TransportError):
    pass


class Result:
    __slots__ = ("value", "event", "exception")

    def __init__(self):
        self.value: Any = None
        self.event: asyncio.Event = asyncio.Event()

        # Set instead of `value` when no answer can arrive; `send()` re-raises it.
        self.exception: Exception | None = None


class Session:
    START_TIMEOUT = 2
    STOP_TIMEOUT = 2
    WAIT_TIMEOUT = 15
    SLEEP_THRESHOLD = 10
    MAX_RETRIES = 10
    ACKS_THRESHOLD = 10
    PING_INTERVAL = 5
    RETRY_DELAY = 1
    STORED_MSG_IDS_MAX_SIZE = 1000 * 2
    CRYPTO_EXECUTOR_WORKERS = 1
    MAX_CONSECUTIVE_IGNORED = 30

    # Reconnects in a row on one transport error before the delay stops doubling, about a
    #  minute in all. TDLib backs off on `-429` and never gives up on it; on `-404` it checks
    #  the key and logs out only if that check fails. Nothing here checks it, so a run of
    #  `-404` past the limit stands in for the check and stops the session:
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/telegram/net/ConnectionCreator.cpp#L106-L108
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/telegram/net/ConnectionCreator.cpp#L571-L575
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/telegram/net/Session.cpp#L629-L662
    TRANSPORT_ERROR_RETRIES = 6

    # How long an owed ack waits for `ACKS_THRESHOLD` before it is sent anyway, counted from
    #  the oldest one. TDLib's `ACK_DELAY`, which it also counts from the first ack it holds:
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/mtproto/SessionConnection.h#L129
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/mtproto/SessionConnection.cpp#L897-L901
    ACKS_INTERVAL = 30

    # TDLib asks for a new pool when the pool is empty or the current salt has under a
    #  minute left, and never more often than once a minute. Both thresholds and the
    #  count are TDLib's:
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/mtproto/AuthData.h#L233-L245
    #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/mtproto/SessionConnection.cpp#L949-L954
    FUTURE_SALTS_COUNT = 64
    FUTURE_SALTS_THRESHOLD = 60
    FUTURE_SALTS_INTERVAL = 60

    def __init__(
        self,
        client: pyrogram.Client,
        dc_id: int,
        server_address: str,
        port: int,
        auth_key: bytes,
        test_mode: bool,
        is_media: bool = False,
        is_cdn: bool = False,
    ):
        self.client = client
        self.dc_id = dc_id
        self.server_address = server_address
        self.port = port
        self.auth_key = auth_key
        self.test_mode = test_mode
        self.is_media = is_media
        self.is_cdn = is_cdn

        self.connection: Connection | None = None

        self._state = SessionState.STOPPED
        self._state_lock = asyncio.Lock()

        self.auth_key_id = sha1(auth_key).digest()[-8:]

        self.session_id = os.urandom(8)
        self.msg_factory = MsgFactory(self.client)

        self.salt = 0
        self.salt_valid_until: float = 0.0

        # A salt changes every 30 minutes and the old one is accepted for a further 1800
        #  seconds, so a session holding a single one is wrong within the hour:
        #  https://core.telegram.org/mtproto/description (Terminology, "Server Salt").
        self.future_salts: list[FutureSalt] = []
        self._future_salts_requested_at: float = 0.0

        self.ignore_count = 0

        self._transport_error: int = 0
        self._transport_error_count: int = 0
        self._auth_key_gone = asyncio.Event()

        self.pending_acks: set[int] = set()

        # When the oldest ack in `pending_acks` was queued, on `time.monotonic()` rather than
        #  `Client.server_time`, which jumps whenever the clock is corrected.
        self._acks_owed_since: float | None = None

        self.results: dict[int, Result] = {}

        self.stored_msg_ids: list[int] = []
        self.recent_msg_ids: list[int] = []

        self.ping_task: asyncio.Task | None = None
        self.ping_task_event = asyncio.Event()

        self.recv_task: asyncio.Task | None = None

        self.pending_tasks: set[asyncio.Task] = set()

        self.is_started = asyncio.Event()
        self.restart_lock = asyncio.Lock()

        # Never cleared: a stopped session is replaced rather than started again, since
        #  every caller that stops one then asks `Client.get_session()` to build a fresh one.
        self._must_stay_stopped: bool = False

    @property
    def state(self) -> SessionState:
        """Get current session state"""
        return self._state

    async def _set_state(self, new_state: SessionState) -> None:
        """Set session state"""
        async with self._state_lock:
            old_state = self._state
            self._state = new_state

            log.debug("Session state changed: %s -> %s", old_state.name, new_state.name)

    def _create_tracked_task(self, coroutine: Coroutine[Any, Any, Any]) -> asyncio.Task:
        # The set is what `stop()` waits on, and it is also the strong reference the
        #  loop does not hold: an unreferenced task can be collected mid-execution.
        #  https://docs.python.org/3/library/asyncio-task.html#creating-tasks
        task = asyncio.create_task(coroutine)

        self.pending_tasks.add(task)
        task.add_done_callback(self.pending_tasks.discard)

        return task

    async def _wait_pending_tasks(self) -> None:
        # A tracked `handle_packet` spawns a tracked `handle_updates`, so one round can
        #  leave a task behind. Every level is already running, so the loop ends.
        while self.pending_tasks:
            round_tasks = set(self.pending_tasks)
            _, running = await asyncio.wait(round_tasks, timeout=self.STOP_TIMEOUT)

            # Both waits inside `invoke` run for `WAIT_TIMEOUT`: for `is_started`, which
            #  stopping has just cleared, and for an answer that is not coming. So a task
            #  caught mid-request would hold the shutdown that long.
            for task in running:
                task.cancel()

            for result in await asyncio.gather(*round_tasks, return_exceptions=True):
                if isinstance(result, Exception):
                    log.error("Task failed while the session was stopping", exc_info=result)

    async def start(self):
        if self._state in (SessionState.STARTED, SessionState.STARTING):
            log.debug("Session already started")
            return

        await self._set_state(SessionState.STARTING)

        self.connection = self.client.connection_factory(
            dc_id=self.dc_id,
            server_address=self.server_address,
            port=self.port,
            test_mode=self.test_mode,
            proxy=self.client.proxy,
            media=self.is_media,
            protocol_factory=self.client.protocol_factory,
            crypto_executor_workers=self.CRYPTO_EXECUTOR_WORKERS,
        )

        try:
            await self.connection.connect()

            self.recv_task = asyncio.create_task(self.recv_worker())

            await self.send(raw.functions.Ping(ping_id=0), timeout=self.START_TIMEOUT)

            init_connection_params = self.client.init_connection_params

            # Telegram wants to know which proxy a client sits behind.
            proxy_address = client_proxy_address(self.client.proxy)
            client_proxy: raw.types.InputClientProxy | None = None

            if proxy_address is not None:
                client_proxy = raw.types.InputClientProxy(
                    address=proxy_address.hostname,
                    port=proxy_address.port,
                )

            if isinstance(init_connection_params, dict):
                init_connection_params = utils.obj_to_jsonvalue(init_connection_params)

            if not self.is_cdn:
                await self.send(
                    raw.functions.InvokeWithLayer(
                        layer=layer,
                        query=raw.functions.InitConnection(
                            api_id=await self.client.storage.api_id(),
                            app_version=self.client.app_version,
                            device_model=self.client.device_model,
                            system_version=self.client.system_version,
                            system_lang_code=self.client.system_lang_code,
                            lang_pack=self.client.lang_pack,
                            lang_code=self.client.lang_code,
                            query=raw.functions.help.GetConfig(),
                            params=init_connection_params,
                            proxy=client_proxy,
                        ),
                    ),
                    timeout=self.START_TIMEOUT,
                )

            self.ping_task = asyncio.create_task(self.ping_worker())

            log.info("Session initialized: Kurigram v%s (Layer %s)", pyrogram.__version__, layer)
            log.info("Device: %s - %s", self.client.device_model, self.client.app_version)
            log.info("System: %s (%s)", self.client.system_version, self.client.lang_code)
        except (AuthKeyDuplicated, Unauthorized) as e:
            await self.stop()
            raise e
        except (OSError, RPCError, BadMsgNotification) as e:
            if (
                isinstance(e, BadMsgNotification)
                and e.code not in BadMsgNotification.RESENDABLE_CODES
            ):
                await self.stop()
                raise

            log.info("Restarting session due to - %s - %s", e.__class__.__name__, e)
            asyncio.create_task(self.restart())
            return
        except Exception as e:
            await self.stop()
            raise e

        await self._set_state(SessionState.STARTED)
        self.is_started.set()

        log.info("Session started")

        if callable(self.client.connect_handler):
            try:
                await self.client.connect_handler(self.client, self)
            except Exception as e:
                log.exception(e)

    async def stop(self):
        # `restart()` reads this, and the flag is set before the state check below so a
        #  stop that arrives while a restart is already between its own `stop()` and
        #  `start()` still counts.
        self._must_stay_stopped = True

        await self._stop()

    async def _stop(self) -> None:
        if self._state in (SessionState.STOPPED, SessionState.STOPPING):
            log.debug("Session already stopped")
            return

        await self._set_state(SessionState.STOPPING)

        self.ignore_count = 0

        self.is_started.clear()

        self.stored_msg_ids.clear()

        # `pending_acks` is kept: a msg id belongs to the session, which outlives a
        #  restart, so the server re-sends what was not acked to the next connection
        #  and `handle_packet` skips it by this set. Cleared, the re-sent message fails
        #  the msg id check and the restart loops.
        #  https://core.telegram.org/mtproto/description#message-identifier-msg-id

        # Nothing re-sends a pending waiter's request, so no answer can arrive:
        #  failing each waiter here turns a silent `WAIT_TIMEOUT` into an immediate, accurate error.
        for result in self.results.values():
            result.exception = (
                AuthKeyNotFound(_AUTH_KEY_NOT_FOUND_MESSAGE)
                if self._auth_key_gone.is_set()
                else TimeoutError("Session stopped before an answer arrived")
            )
            result.event.set()

        self.results.clear()

        self.ping_task_event.set()

        if self.ping_task is not None:
            await self._wait_worker(self.ping_task)
            self.ping_task = None

        self.ping_task_event.clear()

        await self.connection.close()

        if self.recv_task is not None:
            await self._wait_worker(self.recv_task)
            self.recv_task = None

        await self._wait_pending_tasks()

        await self._set_state(SessionState.STOPPED)

        log.info("Session stopped")

        if callable(self.client.disconnect_handler):
            try:
                await self.client.disconnect_handler(self.client, self)
            except Exception as e:
                log.exception(e)

    def _give_up(self) -> None:
        log.error(
            "Stopping %s: transport error 404 on %s connections in a row, the server no longer knows its auth key",
            self,
            self._transport_error_count,
        )

        self._auth_key_gone.set()

        if self.is_media:
            self._leave_client()

        # Not awaited: `stop()` waits for the receive worker, which is the caller.
        asyncio.create_task(self.stop())

    def _leave_client(self) -> None:
        """Take a media session that gave up out of the client, so the next call gets a new one.

        https://github.com/kurigram-org/kurigram/issues/565. Left in `Client.media_sessions`, the
        stopped session is what `Client.get_session()` keeps handing out.
        """
        media_sessions = self.client.media_sessions

        if media_sessions.get(self.dc_id) is self:
            del media_sessions[self.dc_id]

        # Off the home DC the key comes from the DC's session in `Client.sessions`, so a new media
        #  session would borrow the same rejected key: that session goes too, and `get_session()`
        #  then creates and exports a fresh key. On the home DC the key is the account's own and
        #  is not in `Client.sessions`, so nothing else is touched.
        dc_session = self.client.sessions.get(self.dc_id)

        if dc_session is not None and dc_session.auth_key == self.auth_key:
            del self.client.sessions[self.dc_id]
            asyncio.create_task(dc_session.stop())

    async def _wait_started_or_auth_key_gone(self) -> bool:
        waits = {
            asyncio.ensure_future(self.is_started.wait()),
            asyncio.ensure_future(self._auth_key_gone.wait()),
        }

        done, pending = await asyncio.wait(
            waits,
            timeout=self.WAIT_TIMEOUT,
            return_when=asyncio.FIRST_COMPLETED,
        )

        for wait in pending:
            wait.cancel()

        return bool(done)

    @staticmethod
    async def _wait_worker(task: asyncio.Task) -> None:
        # `await task` re-raised what a dead worker died with, which aborted `_stop()`
        #  in `STOPPING` for good: every later call failed with `Waited 15s to invoke`.
        #  `asyncio.wait` never raises it. https://docs.python.org/3/library/asyncio-task.html#asyncio.wait
        await asyncio.wait([task])

        if not task.cancelled() and task.exception() is not None:
            log.error("Worker failed before the session stopped", exc_info=task.exception())

    async def restart(self):
        async with self.restart_lock:
            if self.stored_msg_ids:
                self.recent_msg_ids = self.stored_msg_ids[:30]

            await self._stop()

            if self._transport_error_count:
                retry = min(self._transport_error_count, self.TRANSPORT_ERROR_RETRIES)
                await asyncio.sleep(self.RETRY_DELAY * 2 ** (retry - 1))

            if self._must_stay_stopped:
                return

            await self.start()

            # `stop()` does not take `restart_lock`, because `start()` calls `stop()` on
            #  failure and would deadlock on it. So a stop landing inside `start()` is
            #  undone here rather than prevented.
            if self._must_stay_stopped:
                await self._stop()

    async def handle_packet(self, packet):
        try:
            data = await asyncio.get_running_loop().run_in_executor(
                self.connection.protocol.crypto_executor,
                mtproto.unpack,
                BytesIO(packet),
                self.session_id,
                self.auth_key,
                self.auth_key_id,
            )
        except ValueError as e:
            log.debug(e)
            log.info("Restarting session due to - %s - %s", e.__class__.__name__, e)
            asyncio.create_task(self.restart())
            return

        # A packet that decrypts proves the server still knows the key.
        self._transport_error_count = 0

        messages = data.body.messages if isinstance(data.body, MsgContainer) else [data]

        log.debug("Received: %s", data)

        for msg in messages:
            # A clock notification after the first message has `seq_no` above 0, and its
            #  resend needs the corrected clock too.
            #  https://core.telegram.org/mtproto/service_messages_about_messages#notice-of-ignored-error-message
            #  https://github.com/LonamiWebs/Telethon/blob/afe900f45d74221df03e7fe6f176a1472f16afb4/telethon/network/mtprotosender.py#L775-L780
            clock_is_off: bool = (
                isinstance(msg.body, raw.types.BadMsgNotification)
                and msg.body.error_code in BadMsgNotification.CLOCK_CODES
            )

            if msg.seq_no == 0 or clock_is_off:
                self.client._set_server_time(msg.msg_id)

            # The factory never goes below the rejected `msg_id`, so after code 17 the
            #  resend stays as far ahead as the clock was.
            #  https://github.com/LonamiWebs/Telethon/blob/afe900f45d74221df03e7fe6f176a1472f16afb4/telethon/network/mtprotostate.py#L254-L267
            if clock_is_off:
                self.msg_factory.reset_message_identity()

            if msg.seq_no % 2 != 0:
                if msg.msg_id in self.pending_acks:
                    continue
                else:
                    self.pending_acks.add(msg.msg_id)

            try:
                if len(self.stored_msg_ids) > Session.STORED_MSG_IDS_MAX_SIZE:
                    del self.stored_msg_ids[: Session.STORED_MSG_IDS_MAX_SIZE // 2]

                if msg.msg_id in self.recent_msg_ids:
                    self.recent_msg_ids.remove(msg.msg_id)
                    raise SecurityCheckMismatch(
                        "The msg_id is belong to most recent closed connection."
                    )

                if self.stored_msg_ids:
                    if msg.msg_id < self.stored_msg_ids[0]:
                        raise SecurityCheckMismatch(
                            "The msg_id is lower than all the stored values"
                        )

                    if msg.msg_id in self.stored_msg_ids:
                        raise SecurityCheckMismatch(
                            "The msg_id is equal to any of the stored values"
                        )

                    time_diff = (
                        msg.msg_id - (await self.msg_factory.allocate_message_identity())
                    ) / 2**32

                    if time_diff > 30:
                        raise SecurityCheckMismatch(
                            "The msg_id belongs to over 30 seconds in the future. "
                            "Most likely the client time has to be synchronized."
                        )

                    if time_diff < -300:
                        raise SecurityCheckMismatch(
                            "The msg_id belongs to over 300 seconds in the past. "
                            "Most likely the client time has to be synchronized."
                        )

                    self.ignore_count = 0
            except SecurityCheckMismatch as e:
                log.info("Discarding packet: %s", e)

                self.ignore_count += 1

                if self.ignore_count >= self.MAX_CONSECUTIVE_IGNORED:
                    log.info("Restarting session due to - %s - %s", e.__class__.__name__, e)
                    asyncio.create_task(self.restart())

                # A container mixes re-sent messages with new ones, so the rest of it,
                #  the `Pong` that `start()` waits for included, is still handled.
                continue
            else:
                bisect.insort(self.stored_msg_ids, msg.msg_id)

            if isinstance(msg.body, (raw.types.MsgDetailedInfo, raw.types.MsgNewDetailedInfo)):
                self.pending_acks.add(msg.body.answer_msg_id)
                continue

            if isinstance(msg.body, raw.types.NewSessionCreated):
                continue

            msg_id = None

            if isinstance(msg.body, raw.types.BadServerSalt):
                msg_id = msg.body.bad_msg_id

                # Taken here rather than in `send()`, which only ever sees an answer
                #  somebody awaited. `ping_worker` sends with `wait_response=False`, so a
                #  salt offered in reply to a ping was dropped and an idle media session
                #  kept a retired one until every request on it timed out.
                #  https://core.telegram.org/mtproto/service_messages_about_messages#notice-of-ignored-error-message
                self.salt = msg.body.new_server_salt
            elif isinstance(msg.body, raw.types.BadMsgNotification):
                msg_id = msg.body.bad_msg_id
            elif isinstance(msg.body, (FutureSalts, raw.types.RpcResult)):
                msg_id = msg.body.req_msg_id
            elif isinstance(msg.body, raw.types.Pong):
                msg_id = msg.body.msg_id
            else:
                if self.client is not None:
                    self._create_tracked_task(self.client.handle_updates(msg.body))

            if msg_id in self.results:
                self.results[msg_id].value = getattr(msg.body, "result", msg.body)
                self.results[msg_id].event.set()

        await self._send_acks()

    async def _send_acks(self) -> None:
        """Acknowledge the server messages in `pending_acks` once enough are owed or the oldest has waited long enough"""
        if not self.pending_acks:
            return

        now = time.monotonic()

        # The first call to find an ack owed is the `handle_packet` that queued it, so the
        #  wait counts from the oldest ack, as TDLib's does.
        if self._acks_owed_since is None:
            self._acks_owed_since = now

        # Telegram has a client send its acks on their own, rather than with its next query,
        #  once many are owed or nothing else has gone out for a long time. This session never
        #  adds them to a query, so these two are the only ways they leave. TDLib sends them
        #  at the latest `ACK_DELAY` after the first one, and at once past a count:
        #  https://core.telegram.org/mtproto/service_messages_about_messages#acknowledgment-of-receipt
        #  https://github.com/tdlib/td/blob/d1085f9cebc5a62379991ae1652673954f229c1f/td/mtproto/SessionConnection.cpp#L897-L911
        if (
            len(self.pending_acks) < self.ACKS_THRESHOLD
            and now - self._acks_owed_since < self.ACKS_INTERVAL
        ):
            return

        msg_ids = list(self.pending_acks)

        log.debug("Sending %s acks", len(msg_ids))

        try:
            await self.send(raw.types.MsgsAck(msg_ids=msg_ids), False)
        except OSError:
            pass
        else:
            # Only what was sent: another `handle_packet` may have queued ids during the
            #  `await`, and an id dropped before it is acked is re-sent by the server to the
            #  next connection: https://core.telegram.org/mtproto/description#content-related-message
            self.pending_acks.difference_update(msg_ids)

            # Those late ids start their own wait.
            self._acks_owed_since = time.monotonic() if self.pending_acks else None

    def _current_salt(self, server_time: float) -> int:
        """Get the salt valid at `server_time`, dropping the ones it has passed"""
        while self.future_salts and self.future_salts[0].valid_since <= server_time:
            salt = self.future_salts.pop(0)

            self.salt = salt.salt
            self.salt_valid_until = salt.valid_until

        return self.salt

    async def _update_future_salts(self) -> None:
        server_time = self.client.server_time

        if server_time - self._future_salts_requested_at < self.FUTURE_SALTS_INTERVAL:
            return

        # Promote first, so `salt_valid_until` is the one actually in use right now.
        self._current_salt(server_time)

        if self.future_salts and self.salt_valid_until - server_time > self.FUTURE_SALTS_THRESHOLD:
            return

        self._future_salts_requested_at = server_time

        # The same budget `start()` gives its own round trips, rather than the whole
        #  `WAIT_TIMEOUT`: `stop()` waits on this task, and the request is pre-emptive,
        #  so an answer that does not arrive is asked for again a minute later.
        future_salts = await self.send(
            raw.functions.GetFutureSalts(num=self.FUTURE_SALTS_COUNT),
            timeout=self.START_TIMEOUT,
        )

        self.future_salts = sorted(future_salts.salts, key=lambda salt: salt.valid_since)

    async def ping_worker(self):
        log.info("PingTask started")

        while True:
            try:
                await asyncio.wait_for(self.ping_task_event.wait(), self.PING_INTERVAL)
            except asyncio.TimeoutError:
                pass
            else:
                break

            try:
                await self.send(
                    raw.functions.PingDelayDisconnect(
                        ping_id=await self.msg_factory.allocate_message_identity(),
                        disconnect_delay=self.WAIT_TIMEOUT + 10,
                    ),
                    wait_response=False,
                )
            except OSError as e:
                log.info("Restarting session due to - %s - %s", e.__class__.__name__, e)
                asyncio.create_task(self.restart())
                break
            except RPCError:
                pass

            try:
                await self._update_future_salts()

            # Only logged: the current salt still has a minute of life, and a
            #  `BadServerSalt` recovers the session anyway. `send` reports an answer
            #  that never came as `TimeoutError`, which is an `OSError`.
            except (OSError, RPCError, BadMsgNotification) as e:
                log.info("Could not get future salts - %s - %s", e.__class__.__name__, e)

            # A `Pong` needs no ack, so pings never bring `pending_acks` to `ACKS_THRESHOLD`,
            #  and in a quiet session only this call lets `ACKS_INTERVAL` send what is owed:
            #  https://core.telegram.org/mtproto/service_messages#ping-messages-ping-pong
            await self._send_acks()

        log.info("PingTask stopped")

    async def recv_worker(self):
        log.info("NetworkTask started")

        while True:
            packet = await self.connection.recv()

            if packet is None or len(packet) == 4:
                if packet:
                    error_code = -Int.read(BytesIO(packet))
                    error_msg = _TRANSPORT_ERRORS.get(error_code, "unknown error")

                    log.warning("Server sent transport error: %s (%s)", error_code, error_msg)

                    if error_code != self._transport_error:
                        self._transport_error = error_code
                        self._transport_error_count = 0

                    self._transport_error_count += 1

                    if (
                        error_code == 404
                        and self._transport_error_count > self.TRANSPORT_ERROR_RETRIES
                    ):
                        self._give_up()

                if self.is_started.is_set():
                    if packet:
                        error = f"Server sent transport error - {error_code} - ({error_msg})."
                    else:
                        error = "Server sent a null packet."

                    log.info("Restarting session due to - %s", error)
                    asyncio.create_task(self.restart())

                break

            self._create_tracked_task(self.handle_packet(packet))

        log.info("NetworkTask stopped")

    async def send(self, data: TLObject, wait_response: bool = True, timeout: float = WAIT_TIMEOUT):
        message = await self.msg_factory.create(data)
        msg_id = message.msg_id

        # Held locally as well: `_stop()` empties `self.results` when it fails the
        #  pending waiters, so the dict entry may be gone by the time the wait ends.
        pending_result: Result | None = None

        if wait_response:
            pending_result = Result()
            self.results[msg_id] = pending_result

        log.debug("Sent: %s", message)

        try:
            payload = await asyncio.get_running_loop().run_in_executor(
                self.connection.protocol.crypto_executor,
                mtproto.pack,
                message,
                self._current_salt(self.client.server_time),
                self.session_id,
                self.auth_key,
                self.auth_key_id,
            )
            await self.connection.send(payload)

            if pending_result is not None:
                try:
                    await asyncio.wait_for(pending_result.event.wait(), timeout)
                except asyncio.TimeoutError:
                    pass
        finally:
            self.results.pop(msg_id, None)

        if pending_result is not None:
            if pending_result.exception is not None:
                raise pending_result.exception

            result = pending_result.value

            if result is None:
                raise TimeoutError("Request timed out")

            if isinstance(result, raw.types.RpcError):
                if isinstance(
                    data, (raw.functions.InvokeWithoutUpdates, raw.functions.InvokeWithTakeout)
                ):
                    data = data.query

                RPCError.raise_it(result, type(data))

            if isinstance(result, raw.types.BadMsgNotification):
                raise BadMsgNotification(result.error_code)

            # `handle_packet` has already taken the new salt, so this only re-sends.
            if isinstance(result, raw.types.BadServerSalt):
                return await self.send(data, wait_response, timeout)

            return result

    async def invoke(
        self,
        query: TLObject,
        retries: int = MAX_RETRIES,
        timeout: float = WAIT_TIMEOUT,
        sleep_threshold: float = SLEEP_THRESHOLD,
        retry_delay: float = RETRY_DELAY,
    ):
        if isinstance(query, (raw.functions.InvokeWithoutUpdates, raw.functions.InvokeWithTakeout)):
            inner_query = query.query
        else:
            inner_query = query

        query_name = ".".join(inner_query.QUALNAME.split(".")[1:])

        for attempt in range(1, retries + 1):
            # A failed send can wake up while restart() is still reconnecting.
            woken = await self._wait_started_or_auth_key_gone()

            if self._auth_key_gone.is_set():
                raise AuthKeyNotFound(_AUTH_KEY_NOT_FOUND_MESSAGE)

            if not woken:
                raise TimeoutError(
                    f'Waited {self.WAIT_TIMEOUT}s to invoke "{query_name}", and {self} is not started'
                )

            try:
                return await self.send(query, timeout=timeout)
            except (FloodWait, FloodPremiumWait) as e:
                amount = e.seconds

                if amount is None or amount > sleep_threshold >= 0:
                    raise

                log.warning(
                    '[%s] Waiting for %s seconds before continuing (required by "%s")',
                    self.client.name,
                    amount,
                    query_name,
                )

                await asyncio.sleep(amount)
            except BadMsgNotification as e:
                if e.code not in BadMsgNotification.RESENDABLE_CODES:
                    raise

                log.warning(
                    '[%s] Resending "%s" (attempt %s) due to: %s',
                    self.client.name,
                    query_name,
                    attempt,
                    e,
                )
            except (OSError, InternalServerError, ServiceUnavailable) as e:
                # `TCP.send` raises a bare `TimeoutError`, an `OSError` whose `str()` is
                #  empty, so without the `repr` fallback the line would end at "due to: ".
                #  `pyrogram/connection/transport/tcp/tcp.py:505`.
                log.warning(
                    '[%s] Retrying "%s" (attempt %s) due to: %s',
                    self.client.name,
                    query_name,
                    attempt,
                    str(e) or repr(e),
                )

                await asyncio.sleep(retry_delay)

        raise TimeoutError(f'Failed to invoke "{query_name}" after {retries} retries')

    def __str__(self) -> str:
        return f"Session(dc_id={self.dc_id}, test_mode={self.test_mode}, is_media={self.is_media}, is_cdn={self.is_cdn}, state={self._state.name})"
