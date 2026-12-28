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
from os import urandom

from pyrogram.errors import SecurityCheckMismatch, UnknownConstructorError
from pyrogram.raw.core import Int, Long, Message, MsgContainer, TLObject
from pyrogram.raw.types import RpcResult
from . import aes


def _answered_request_ids(message: BytesIO) -> list[int]:
    """The `req_msg_id` of every unreadable `rpc_result` in a written `message`, containers included."""
    message.read(12)  # msg_id (8), seqno (4)
    body = BytesIO(message.read(Int.read(message)))
    constructor_id = Int.read(body, False)

    if constructor_id == RpcResult.ID:
        request_id = Long.read(body)

        try:
            TLObject.read(body)
        except KeyError:
            return [request_id]

        return []

    if constructor_id != MsgContainer.ID:
        return []

    return [request_id for _ in range(Int.read(body)) for request_id in _answered_request_ids(body)]


def kdf(auth_key: bytes, msg_key: bytes, outgoing: bool) -> tuple:
    # https://core.telegram.org/mtproto/description#defining-aes-key-and-initialization-vector
    x = 0 if outgoing else 8

    sha256_a = sha256(msg_key + auth_key[x : x + 36]).digest()
    sha256_b = sha256(auth_key[x + 40 : x + 76] + msg_key).digest()  # 76 = 40 + 36

    aes_key = sha256_a[:8] + sha256_b[8:24] + sha256_a[24:32]
    aes_iv = sha256_b[:8] + sha256_a[8:24] + sha256_b[24:32]

    return aes_key, aes_iv


def pack(
    message: Message, salt: int, session_id: bytes, auth_key: bytes, auth_key_id: bytes
) -> bytes:
    prefix = Long(salt) + session_id
    data = message.write()
    padding = urandom(-(len(prefix) + len(data) + 12) % 16 + 12)
    data = b"".join((prefix, data, padding))

    # 88 = 88 + 0 (outgoing message)
    digest = sha256(auth_key[88 : 88 + 32])
    digest.update(data)
    msg_key = digest.digest()[8:24]
    aes_key, aes_iv = kdf(auth_key, msg_key, True)

    return auth_key_id + msg_key + aes.ige256_encrypt(data, aes_key, aes_iv)


def unpack(b: BytesIO, session_id: bytes, auth_key: bytes, auth_key_id: bytes) -> Message:
    SecurityCheckMismatch.check(b.read(8) == auth_key_id, "b.read(8) == auth_key_id")

    msg_key = b.read(16)
    aes_key, aes_iv = kdf(auth_key, msg_key, False)
    plaintext = aes.ige256_decrypt(b.read(), aes_key, aes_iv)
    data = BytesIO(plaintext)
    data.seek(8)  # Salt

    # https://core.telegram.org/mtproto/security_guidelines#checking-session-id
    SecurityCheckMismatch.check(data.read(8) == session_id, "data.read(8) == session_id")

    # Checked before the body is read, since an unreadable one is still trusted for the
    #  `req_msg_id` of each answer it carries.
    # https://core.telegram.org/mtproto/security_guidelines#checking-sha256-hash-value-of-msg-key
    # 96 = 88 + 8 (incoming message)
    digest = sha256(auth_key[96 : 96 + 32])
    digest.update(plaintext)
    SecurityCheckMismatch.check(msg_key == digest.digest()[8:24], "Invalid incoming msg_key")

    try:
        message = Message.read(data)
    except KeyError as e:
        if e.args[0] == 0:
            raise ConnectionError("Received empty data. Check your internet connection.") from e

        data.seek(16)  # salt (8), session_id (8)

        raise UnknownConstructorError(
            e.args[0],
            request_ids=_answered_request_ids(data),
        ) from e

    # https://core.telegram.org/mtproto/security_guidelines#checking-message-length
    # Skip salt (8) + session_id (8) + msg_id (8) + seq_no (4) + length (4)
    payload_size = len(plaintext) - 32
    padding_size = len(plaintext) - data.tell()
    SecurityCheckMismatch.check(12 <= padding_size <= 1024, "12 <= len(padding) <= 1024")
    SecurityCheckMismatch.check(payload_size % 4 == 0, "len(payload) % 4 == 0")

    # https://core.telegram.org/mtproto/security_guidelines#checking-msg-id
    SecurityCheckMismatch.check(message.msg_id % 2 != 0, "message.msg_id % 2 != 0")

    return message
