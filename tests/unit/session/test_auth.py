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

from hashlib import sha1, sha256
from io import BytesIO
from typing import Final
from unittest.mock import AsyncMock, Mock

import pytest

from pyrogram import raw
from pyrogram.crypto import prime, rsa
from pyrogram.errors import SecurityCheckMismatch
from pyrogram.session import Auth, auth

_MAIN_KEY: Final[int] = -3414540481677951611
_TEST_KEY: Final[int] = -5595554452916591101
_LEGACY_KEY: Final[int] = -4344800451088585951
_CDN_203_KEY: Final[int] = -4960899639492471258


def test_auth_pack_serializes_once() -> None:
    body = raw.functions.Ping(ping_id=1).write()
    request = Mock(write=Mock(return_value=body))
    packet = Auth.pack(request, 1700000000.0)

    request.write.assert_called_once_with()
    assert int.from_bytes(packet[16:20], "little") == len(body)
    assert packet[20:] == body


def _exchange(
    *,
    test_mode: bool,
    fingerprints: list[int],
    is_cdn: bool = False,
) -> tuple[Auth, AsyncMock]:
    # The server values for `pq`, `p` and `q` come from the Telegram example.
    #  https://core.telegram.org/mtproto/samples-auth_key
    response = raw.types.ResPQ(
        nonce=int.from_bytes(bytes(range(16)), "little"),
        server_nonce=1,
        pq=bytes.fromhex("2e9cdb98c80cda4b"),
        server_public_key_fingerprints=fingerprints,
    )

    client = Mock(server_time=1700000000.0)
    connection = AsyncMock()
    connection.recv.side_effect = [
        Auth.pack(response, client.server_time),
        ConnectionError("stop after req_DH_params"),
    ]

    client.connection_factory.return_value = connection
    exchange = Auth(
        client,
        dc_id=2,
        server_address="127.0.0.1",
        port=443,
        test_mode=test_mode,
        is_cdn=is_cdn,
    )

    exchange.MAX_RETRIES = 0

    return exchange, connection


# Reference ciphertext digests computed independently with OpenSSL AES-IGE and the
#  public keys from TDLib. The first padded block exceeds the modulus only
#  for the test DC, so that case also checks the retry in step 4.1.
@pytest.mark.parametrize(
    ("test_mode", "fingerprint", "expected_digest"),
    [
        (False, _MAIN_KEY, "4ff274b69b4d35d646cc1a6481a9c0430793b195a7b18d049b31fd1d131aff03"),
        (True, _TEST_KEY, "313dd897d7a69d25cbc8393f82ff11d730acc8705d3614a94f3659d3756bdb68"),
    ],
)
async def test_auth_sends_rsa_padded_dc_request(
    monkeypatch: pytest.MonkeyPatch,
    test_mode: bool,
    fingerprint: int,
    expected_digest: str,
) -> None:
    exchange, connection = _exchange(
        test_mode=test_mode,
        fingerprints=[_LEGACY_KEY, _TEST_KEY, _MAIN_KEY],
    )

    monkeypatch.setattr(auth, "urandom", lambda size: bytes(range(size)))
    monkeypatch.setattr(prime, "decompose", lambda pq: 1786331737)
    randomness = Mock(side_effect=[bytes(range(92)), b"\x01" * 32, b"\x02" * 32])
    monkeypatch.setattr(rsa, "urandom", randomness)

    with pytest.raises(ConnectionError, match="stop after req_DH_params"):
        await exchange.create()

    request = Auth.unpack(BytesIO(connection.send.await_args.args[0]))
    assert isinstance(request, raw.functions.ReqDHParams)
    assert request.public_key_fingerprint == fingerprint
    assert len(request.encrypted_data) == 256
    assert sha256(request.encrypted_data).hexdigest() == expected_digest


@pytest.mark.parametrize("test_mode", [False, True])
async def test_auth_rejects_keys_from_the_other_environment(test_mode: bool) -> None:
    other_key = _MAIN_KEY if test_mode else _TEST_KEY
    exchange, connection = _exchange(
        test_mode=test_mode,
        fingerprints=[_LEGACY_KEY, other_key],
    )

    with pytest.raises(SecurityCheckMismatch, match="fingerprint"):
        await exchange.create()

    connection.send.assert_awaited_once()


# DC 203 offered these two in a live `req_pq_multi`; the second is in the key table.
async def test_auth_uses_a_cdn_key_on_a_cdn_dc() -> None:
    exchange, connection = _exchange(
        test_mode=False,
        fingerprints=[2825270600542333552, _CDN_203_KEY],
        is_cdn=True,
    )

    with pytest.raises(ConnectionError, match="stop after req_DH_params"):
        await exchange.create()

    request = Auth.unpack(BytesIO(connection.send.await_args.args[0]))
    assert isinstance(request, raw.functions.ReqDHParams)
    assert request.public_key_fingerprint == _CDN_203_KEY


async def test_auth_takes_the_main_key_when_a_cdn_falls_back_to_a_media_dc() -> None:
    exchange, connection = _exchange(
        test_mode=False,
        fingerprints=[_MAIN_KEY],
        is_cdn=True,
    )

    with pytest.raises(ConnectionError, match="stop after req_DH_params"):
        await exchange.create()

    request = Auth.unpack(BytesIO(connection.send.await_args.args[0]))
    assert request.public_key_fingerprint == _MAIN_KEY


@pytest.mark.parametrize("is_cdn", [False, True])
async def test_auth_rejects_a_server_offering_no_usable_key(is_cdn: bool) -> None:
    offered = [_MAIN_KEY + 1] if is_cdn else [_CDN_203_KEY]
    exchange, connection = _exchange(
        test_mode=False,
        fingerprints=offered,
        is_cdn=is_cdn,
    )

    with pytest.raises(SecurityCheckMismatch, match="fingerprint"):
        await exchange.create()

    connection.send.assert_awaited_once()


async def test_auth_applies_server_time_and_signed_salt(monkeypatch: pytest.MonkeyPatch) -> None:
    exchange, _ = _exchange(test_mode=False, fingerprints=[_MAIN_KEY])
    monkeypatch.setattr(auth, "urandom", lambda size: b"\x80" * size)
    monkeypatch.setattr(auth, "time", Mock(time=Mock(return_value=1700000000.25)))
    nonce = int.from_bytes(b"\x80" * 16, "little", signed=True)
    inner = raw.types.ServerDHInnerData(
        nonce=nonce,
        server_nonce=1,
        g=3,
        dh_prime=prime.CURRENT_DH_PRIME.to_bytes(256, "big"),
        g_a=(prime.CURRENT_DH_PRIME // 2).to_bytes(256, "big"),
        server_time=1700000042,
    ).write()
    monkeypatch.setattr(auth.aes, "ige256_decrypt", Mock(return_value=sha1(inner).digest() + inner))
    exchange.invoke = AsyncMock(
        side_effect=[
            raw.types.ResPQ(
                nonce=nonce, server_nonce=1, pq=b"\x0f", server_public_key_fingerprints=[_MAIN_KEY]
            ),
            raw.types.ServerDHParamsOk(nonce=nonce, server_nonce=1, encrypted_answer=b""),
            raw.types.DhGenOk(nonce=nonce, server_nonce=1, new_nonce_hash1=0),
        ]
    )
    monkeypatch.setattr(prime, "decompose", lambda pq: 3)

    await exchange.create()

    assert exchange.client._server_time_offset == 41.75
    assert exchange.server_salt == int.from_bytes(b"\x81" + b"\x80" * 7, "little", signed=True)


def test_rsa_pad_rejects_oversized_input() -> None:
    with pytest.raises(ValueError, match="144"):
        rsa.encrypt_padded(
            bytes(145),
            fingerprint=_MAIN_KEY,
        )
