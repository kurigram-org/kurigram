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
from typing import TYPE_CHECKING

import pyrogram
from pyrogram import raw, utils
from pyrogram.errors import (
    ChannelInvalid,
    ChannelPrivate,
    FloodPremiumWait,
    FloodWait,
    PersistentTimestampInvalid,
    PersistentTimestampOutdated,
    RPCError,
)
from pyrogram.storage import UpdateState
from pyrogram.utils import ZERO_CHANNEL_ID

if TYPE_CHECKING:
    from collections.abc import Iterable

log = logging.getLogger(__name__)


def _is_refused_channel(
    state_id: int,
    *,
    error: BaseException,
) -> bool:
    return (
        state_id < ZERO_CHANNEL_ID
        and isinstance(error, RPCError)
        and not isinstance(error, (FloodWait, FloodPremiumWait))
    )


class RecoverGaps:
    async def recover_gaps(
        self: pyrogram.Client, ids: int | Iterable[int] | None = None
    ) -> tuple[int, int]:
        """Restores updates for the time while the client was offline.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            ids (``int`` | List of ``int``, *optional*):
                Identifiers of the chats to recover, 0 for personal messages and updates.
                If omitted, all known chats will be recovered.

        Returns:
            ``tuple``: The number of recovered messages and other updates is returned.
        """
        message_updates_counter = 0
        other_updates_counter = 0

        states = await self.storage.get_update_states(ids)

        if not states:
            log.info("No states found, skipping recovery")
            return (message_updates_counter, other_updates_counter)

        log.info("Started gaps recovering...")

        # The account's getDifference is what ends a stall, so no channel may stand before it.
        for local_state in sorted(states, key=lambda state: state.id != 0):
            id = local_state.id
            local_pts = local_state.pts
            local_qts = local_state.qts
            local_date = local_state.date
            local_seq = local_state.seq

            # Kurigram does not support recovering gaps for secret chats, so we skip them for now.
            if local_pts is None:
                continue

            skip_state = False

            while True:
                request_pts = local_pts

                try:
                    diff = await self.invoke(
                        raw.functions.updates.GetChannelDifference(
                            channel=utils.get_input_user_or_channel(await self.resolve_peer(id)),
                            filter=raw.types.ChannelMessagesFilterEmpty(),
                            pts=request_pts,
                            limit=10000,
                            force=False,
                        )
                        if id < ZERO_CHANNEL_ID
                        else raw.functions.updates.GetDifference(
                            pts=request_pts, date=local_date, qts=0
                        )
                    )
                except (ChannelPrivate, ChannelInvalid):
                    await self.storage.delete_update_state(id)
                    skip_state = True
                    break
                except (PersistentTimestampOutdated, PersistentTimestampInvalid) as exc:
                    # Repeating the same rejected pts here can monopolize the watchdog
                    #  forever. Keep the progress made so far and try the rest.
                    log.warning("Skipping update recovery for %s at pts %s: %s", id, local_pts, exc)
                    break
                except BaseException as exc:
                    if _is_refused_channel(id, error=exc):
                        # One channel Telegram refuses must not stop the recovery of the rest.
                        log.warning("Skipping update recovery for %s: %s", id, exc)
                        break

                    # What was already dispatched stays recovered when the pass ends here.
                    await self.storage.set_update_state(
                        UpdateState(id, local_pts, local_qts, local_date, local_seq)
                    )

                    raise

                if isinstance(diff, raw.types.updates.DifferenceEmpty):
                    await self.storage.set_update_state(
                        UpdateState(id, local_pts, local_qts, diff.date, diff.seq)
                    )
                    break

                if isinstance(diff, raw.types.updates.DifferenceTooLong):
                    local_pts = diff.pts
                    await self.storage.set_update_state(
                        UpdateState(id, local_pts, local_qts, local_date, local_seq)
                    )
                    continue

                if isinstance(diff, raw.types.updates.Difference):
                    local_pts = diff.state.pts
                    local_date = diff.state.date
                    local_seq = diff.state.seq
                elif isinstance(diff, raw.types.updates.DifferenceSlice):
                    new_pts = diff.intermediate_state.pts
                    no_progress = new_pts == request_pts
                    local_pts = new_pts
                    local_date = diff.intermediate_state.date
                    local_seq = diff.intermediate_state.seq
                elif isinstance(diff, raw.types.updates.ChannelDifferenceEmpty):
                    await self.storage.set_update_state(
                        UpdateState(id, diff.pts, local_qts, local_date, local_seq)
                    )
                    break
                elif isinstance(diff, raw.types.updates.ChannelDifferenceTooLong):
                    local_pts = diff.dialog.pts
                    await self.storage.set_update_state(
                        UpdateState(id, local_pts, local_qts, local_date, local_seq)
                    )
                    continue
                elif isinstance(diff, raw.types.updates.ChannelDifference):
                    local_pts = diff.pts

                users = {i.id: i for i in diff.users}
                chats = {i.id: i for i in diff.chats}

                for message in diff.new_messages:
                    self.dispatcher.enqueue(
                        raw.types.UpdateNewMessage(
                            message=message,
                            pts=local_pts,
                            pts_count=-1,
                        ),
                        users=users,
                        chats=chats,
                    )
                    message_updates_counter += 1

                for update in diff.other_updates:
                    self.dispatcher.enqueue(
                        update,
                        users=users,
                        chats=chats,
                    )
                    other_updates_counter += 1

                if isinstance(diff, raw.types.updates.Difference):
                    break

                if isinstance(diff, raw.types.updates.ChannelDifference) and diff.final:
                    break

                if isinstance(diff, raw.types.updates.DifferenceSlice) and no_progress:
                    break

            if skip_state:
                continue

            await self.storage.set_update_state(
                UpdateState(id, local_pts, local_qts, local_date, local_seq)
            )

        await self.storage.save()

        log.info(
            "Recovered %s messages and %s updates", message_updates_counter, other_updates_counter
        )
        return (message_updates_counter, other_updates_counter)
