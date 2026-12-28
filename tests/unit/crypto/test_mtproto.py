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

from hashlib import sha256
from io import BytesIO

import pytest

from pyrogram import raw
from pyrogram.crypto import aes, mtproto
from pyrogram.errors import SecurityCheckMismatch
from pyrogram.raw.core import Long, Message

_KEY = bytes(range(256))
_KEY_ID = b"key-id--"
_SESSION = b"session-"


def test_outgoing_packet_matches_the_concatenated_wire_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(mtproto, "urandom", bytes)
    message = Message(raw.functions.Ping(ping_id=17), 4, 1)
    data = Long(-1) + _SESSION + message.write()
    data += bytes(-(len(data) + 12) % 16 + 12)
    msg_key = sha256(_KEY[88:120] + data).digest()[8:24]
    key, iv = mtproto.kdf(_KEY, msg_key, True)
    expected = _KEY_ID + msg_key + aes.ige256_encrypt(data, key, iv)

    assert mtproto.pack(message, -1, _SESSION, _KEY, _KEY_ID) == expected


@pytest.mark.parametrize(
    ("padding", "valid"), [(8, False), (12, True), (1024, True), (1028, False)]
)
def test_padding_is_counted_from_the_end_of_the_message(
    monkeypatch: pytest.MonkeyPatch, padding: int, valid: bool
) -> None:
    # Feed the decoder the plaintext to exercise exact padding boundaries.
    monkeypatch.setattr(aes, "ige256_decrypt", lambda data, key, iv: data)
    body = raw.types.Pong(msg_id=4, ping_id=17)
    message = Message(body, 5, 1)
    data = Long(0) + _SESSION + message.write() + bytes(padding)
    key = sha256(_KEY[96:128] + data).digest()[8:24]
    packet = BytesIO(_KEY_ID + key + data)
    if valid:
        assert mtproto.unpack(packet, _SESSION, _KEY, _KEY_ID) == message
    else:
        with pytest.raises(SecurityCheckMismatch, match="padding"):
            mtproto.unpack(packet, _SESSION, _KEY, _KEY_ID)
