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

import pytest

from pyrogram import Client, raw, utils


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Client:
    client = Client(
        name="ephemeral_receiver",
        in_memory=True,
    )

    async def resolve_peer(peer_id: int | str) -> raw.types.InputPeerUser:
        return raw.types.InputPeerUser(
            user_id=int(peer_id),
            access_hash=0,
        )

    monkeypatch.setattr(client, "resolve_peer", resolve_peer)
    return client


@pytest.mark.parametrize(
    ("receiver_user_id", "expected"),
    [
        pytest.param(None, raw.types.InputUserEmpty(), id="omitted"),
        pytest.param(
            42,
            raw.types.InputPeerUser(
                user_id=42,
                access_hash=0,
            ),
            id="given",
        ),
    ],
)
async def test_get_ephemeral_receiver(
    client: Client,
    *,
    receiver_user_id: int | None,
    expected: raw.base.InputPeer | raw.types.InputUserEmpty,
) -> None:
    receiver = await utils.get_ephemeral_receiver(
        client,
        receiver_user_id=receiver_user_id,
    )

    # `repr`, since `TLObject.__eq__` reads only the left side's fields: a field-less
    #  `InputUserEmpty()` equals `None` (`pyrogram/raw/core/tl_object.py:88`).
    assert repr(receiver) == repr(expected)


@pytest.mark.parametrize(
    ("receiver_user_id", "expected"),
    [
        pytest.param(None, None, id="omitted"),
        pytest.param(
            42,
            raw.types.InputPeerUser(
                user_id=7,
                access_hash=0,
            ),
            id="given",
        ),
    ],
)
async def test_get_ephemeral_peer(
    client: Client,
    *,
    receiver_user_id: int | None,
    expected: raw.base.InputPeer | None,
) -> None:
    peer = await utils.get_ephemeral_peer(
        client,
        chat_id=7,
        receiver_user_id=receiver_user_id,
    )

    assert repr(peer) == repr(expected)
