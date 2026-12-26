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
from typing import TYPE_CHECKING, Final
from unittest.mock import AsyncMock, Mock

import pytest

from pyrogram import raw
from pyrogram.crypto import prime, rsa
from pyrogram.errors import SecurityCheckMismatch
from pyrogram.session import Auth, auth

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject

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
        nonce=0,
        server_nonce=1,
        pq=bytes.fromhex("2e9cdb98c80cda4b"),
        server_public_key_fingerprints=fingerprints,
    )

    client = Mock(server_time=1700000000.0)
    connection = AsyncMock()

    def receive() -> bytes:
        request = Auth.unpack(BytesIO(connection.send.await_args.args[0]))
        if isinstance(request, raw.functions.ReqPqMulti):
            response.nonce = request.nonce
            return Auth.pack(response, client.server_time)
        raise ConnectionError("stop after req_DH_params")

    connection.recv.side_effect = receive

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


_NONCE = int.from_bytes(b"\x80" * 16, "little", signed=True)
_NEW_NONCE = b"\x80" * 32


def _key(byte: int = 128) -> bytes:
    b = int.from_bytes(bytes([byte]) * 256, "big")
    return pow(prime.CURRENT_DH_PRIME // 2, b, prime.CURRENT_DH_PRIME).to_bytes(256, "big")


def _confirmation(tag: int, key: bytes) -> int:
    digest = sha1(_NEW_NONCE + bytes([tag]) + sha1(key).digest()[:8]).digest()
    return int.from_bytes(digest[4:], "little", signed=True)


def _dh_exchange(
    monkeypatch: pytest.MonkeyPatch,
    *responses: object,
    inner_nonce: int = _NONCE,
    inner_server_nonce: int = 1,
) -> Auth:
    exchange, _ = _exchange(test_mode=False, fingerprints=[_MAIN_KEY])
    monkeypatch.setattr(rsa, "encrypt_padded", Mock(return_value=bytes(256)))
    exponents = iter(range(128, 140))

    def random_bytes(size: int) -> bytes:
        return bytes([next(exponents) if size == 256 else 128]) * size

    monkeypatch.setattr(auth, "urandom", random_bytes)
    monkeypatch.setattr(auth, "time", Mock(time=Mock(return_value=1700000000.25)))
    nonce = _NONCE
    inner = raw.types.ServerDHInnerData(
        nonce=inner_nonce,
        server_nonce=inner_server_nonce,
        g=3,
        dh_prime=prime.CURRENT_DH_PRIME.to_bytes(256, "big"),
        g_a=(prime.CURRENT_DH_PRIME // 2).to_bytes(256, "big"),
        server_time=1700000042,
    ).write()
    answer = sha1(inner).digest() + inner
    monkeypatch.setattr(
        auth.aes, "ige256_decrypt", Mock(return_value=answer + bytes(-len(answer) % 16))
    )
    exchange.invoke = AsyncMock(
        side_effect=[
            raw.types.ResPQ(
                nonce=nonce, server_nonce=1, pq=b"\x0f", server_public_key_fingerprints=[_MAIN_KEY]
            ),
            *responses,
        ]
    )
    monkeypatch.setattr(prime, "decompose", lambda pq: 3)

    exchange.client._server_time_offset = 0.0
    return exchange


def _dh_ok() -> raw.types.ServerDHParamsOk:
    return raw.types.ServerDHParamsOk(nonce=_NONCE, server_nonce=1, encrypted_answer=bytes(16))


@pytest.mark.parametrize("wrong_type", [False, True])
async def test_invalid_first_answer_stops_before_factorization(
    monkeypatch: pytest.MonkeyPatch, wrong_type: bool
) -> None:
    exchange = _dh_exchange(monkeypatch)
    response = raw.types.ResPQ(
        nonce=0, server_nonce=1, pq=b"\x0f", server_public_key_fingerprints=[_MAIN_KEY]
    )
    exchange.invoke = AsyncMock(return_value=_dh_ok() if wrong_type else response)
    decompose = Mock()
    monkeypatch.setattr(prime, "decompose", decompose)

    with pytest.raises(SecurityCheckMismatch, match="ReqPqMulti"):
        await exchange.create()

    exchange.invoke.assert_awaited_once()
    decompose.assert_not_called()


@pytest.mark.parametrize(
    ("nonce", "server_nonce", "field"), [(0, 1, "nonce"), (_NONCE, 2, "server_nonce")]
)
async def test_wrong_inner_nonce_stops_before_client_dh_params(
    monkeypatch: pytest.MonkeyPatch, nonce: int, server_nonce: int, field: str
) -> None:
    exchange = _dh_exchange(
        monkeypatch, _dh_ok(), inner_nonce=nonce, inner_server_nonce=server_nonce
    )
    with pytest.raises(SecurityCheckMismatch, match=f"ServerDHInnerData {field}"):
        await exchange.create()

    assert exchange.invoke.await_count == 2
    assert exchange.server_salt == exchange.client._server_time_offset == 0


@pytest.mark.parametrize("size", [0, 15])
async def test_invalid_ciphertext_length_stops_before_decryption(
    monkeypatch: pytest.MonkeyPatch, size: int
) -> None:
    response = _dh_ok()
    response.encrypted_answer = bytes(size)
    exchange = _dh_exchange(monkeypatch, response)
    with pytest.raises(SecurityCheckMismatch, match="encrypted_answer length"):
        await exchange.create()
    auth.aes.ige256_decrypt.assert_not_called()


@pytest.mark.parametrize("fault", ["hash", "type", "padding", "truncated"])
async def test_invalid_inner_answer_stops_exchange(
    monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    exchange = _dh_exchange(monkeypatch, _dh_ok())
    answer = auth.aes.ige256_decrypt.return_value
    if fault == "hash":
        answer = bytes(20) + answer[20:]
    elif fault == "truncated":
        body = auth.TLObject.read(BytesIO(answer[20:])).write()[:-4]
        answer = sha1(body).digest() + body
    elif fault == "type":
        body = raw.functions.Ping(ping_id=1).write()
        answer = sha1(body).digest() + body
    else:
        answer += bytes(16)
    auth.aes.ige256_decrypt.return_value = answer

    with pytest.raises(SecurityCheckMismatch, match="ServerDHInnerData"):
        await exchange.create()

    assert exchange.invoke.await_count == 2
    assert exchange.server_salt == exchange.client._server_time_offset == 0


async def test_auth_applies_server_time_and_signed_salt(monkeypatch: pytest.MonkeyPatch) -> None:
    key = _key()
    ok = raw.types.DhGenOk(nonce=_NONCE, server_nonce=1, new_nonce_hash1=_confirmation(1, key))
    exchange = _dh_exchange(monkeypatch, _dh_ok(), ok)

    assert await exchange.create() == key
    assert exchange.client._server_time_offset == 41.75
    assert exchange.server_salt == int.from_bytes(b"\x81" + b"\x80" * 7, "little", signed=True)


@pytest.mark.parametrize("valid", [False, True])
async def test_server_dh_params_fail(monkeypatch: pytest.MonkeyPatch, valid: bool) -> None:
    digest = int.from_bytes(sha1(_NEW_NONCE).digest()[4:], "little", signed=True)
    fail = raw.types.ServerDHParamsFail(
        nonce=_NONCE, server_nonce=1, new_nonce_hash=digest if valid else 0
    )
    exchange = _dh_exchange(monkeypatch, fail)
    with pytest.raises(
        ConnectionError if valid else SecurityCheckMismatch,
        match="ServerDHParamsFail" if valid else "new_nonce_hash",
    ):
        await exchange.create()
    assert exchange.invoke.await_count == 2
    auth.aes.ige256_decrypt.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [
        raw.types.DhGenOk(nonce=_NONCE, server_nonce=1, new_nonce_hash1=0),
        raw.types.DhGenRetry(nonce=_NONCE, server_nonce=1, new_nonce_hash2=0),
        raw.types.DhGenFail(nonce=_NONCE, server_nonce=1, new_nonce_hash3=0),
    ],
)
async def test_invalid_confirmation_stops_exchange(
    monkeypatch: pytest.MonkeyPatch, response: object
) -> None:
    exchange = _dh_exchange(monkeypatch, _dh_ok(), response)
    exchange.MAX_RETRIES = 2
    with pytest.raises(SecurityCheckMismatch, match="new_nonce_hash"):
        await exchange.create()
    assert exchange.invoke.await_count == 3
    assert exchange.server_salt == exchange.client._server_time_offset == 0


async def test_confirmed_dh_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    fail = raw.types.DhGenFail(
        nonce=_NONCE, server_nonce=1, new_nonce_hash3=_confirmation(3, _key())
    )
    exchange = _dh_exchange(monkeypatch, _dh_ok(), fail)
    with pytest.raises(ConnectionError, match="DhGenFail"):
        await exchange.create()
    assert exchange.server_salt == exchange.client._server_time_offset == 0


def _confirmed_ok(
    *,
    nonce: int = _NONCE,
    server_nonce: int = 1,
) -> raw.types.DhGenOk:
    return raw.types.DhGenOk(
        nonce=nonce,
        server_nonce=server_nonce,
        new_nonce_hash1=_confirmation(1, _key()),
    )


@pytest.mark.parametrize(
    ("responses", "message"),
    [
        pytest.param(
            [
                raw.types.ServerDHParamsOk(
                    nonce=0,
                    server_nonce=1,
                    encrypted_answer=b"",
                ),
            ],
            "ReqDHParams nonce",
            id="req-dh-params-nonce",
        ),
        pytest.param(
            [
                raw.types.ServerDHParamsOk(
                    nonce=_NONCE,
                    server_nonce=2,
                    encrypted_answer=b"",
                ),
            ],
            "ReqDHParams server_nonce",
            id="req-dh-params-server-nonce",
        ),
        pytest.param(
            [
                raw.types.DhGenOk(
                    nonce=_NONCE,
                    server_nonce=1,
                    new_nonce_hash1=0,
                ),
            ],
            "Unexpected ReqDHParams response",
            id="req-dh-params-type",
        ),
        pytest.param(
            [_dh_ok(), _confirmed_ok(nonce=0)],
            "SetClientDHParams nonce",
            id="set-client-dh-params-nonce",
        ),
        pytest.param(
            [_dh_ok(), _confirmed_ok(server_nonce=2)],
            "SetClientDHParams server_nonce",
            id="set-client-dh-params-server-nonce",
        ),
        pytest.param(
            [_dh_ok(), _dh_ok()],
            "Unexpected SetClientDHParams response",
            id="set-client-dh-params-type",
        ),
    ],
)
async def test_a_mismatched_answer_stops_exchange(
    monkeypatch: pytest.MonkeyPatch,
    responses: list[TLObject],
    message: str,
) -> None:
    exchange = _dh_exchange(monkeypatch, *responses)
    with pytest.raises(SecurityCheckMismatch, match=f"(?:^|: ){message}$"):
        await exchange.create()
    assert exchange.invoke.await_count == 1 + len(responses)
    assert exchange.server_salt == exchange.client._server_time_offset == 0


async def test_an_out_of_range_g_b_stops_exchange(monkeypatch: pytest.MonkeyPatch) -> None:
    exchange = _dh_exchange(monkeypatch, _dh_ok())
    # `b = 0` makes `g_b = 1`, far below the range the security guidelines ask for.
    monkeypatch.setattr(
        auth,
        "urandom",
        lambda size: bytes(size) if size == 256 else b"\x80" * size,
    )

    with pytest.raises(SecurityCheckMismatch, match="g_b"):
        await exchange.create()
    assert exchange.invoke.await_count == 2


@pytest.mark.parametrize("exhausted", [False, True])
async def test_dh_retry(monkeypatch: pytest.MonkeyPatch, exhausted: bool) -> None:
    first, second = _key(), _key(129)
    retry = raw.types.DhGenRetry(
        nonce=_NONCE, server_nonce=1, new_nonce_hash2=_confirmation(2, first)
    )
    last = (
        raw.types.DhGenRetry(nonce=_NONCE, server_nonce=1, new_nonce_hash2=_confirmation(2, second))
        if exhausted
        else raw.types.DhGenOk(
            nonce=_NONCE, server_nonce=1, new_nonce_hash1=_confirmation(1, second)
        )
    )
    exchange = _dh_exchange(monkeypatch, _dh_ok(), retry, last)
    exchange.MAX_DH_RETRIES = 1
    encrypt = Mock(wraps=auth.aes.ige256_encrypt)
    monkeypatch.setattr(auth.aes, "ige256_encrypt", encrypt)
    if exhausted:
        with pytest.raises(ConnectionError, match="DhGenRetry"):
            await exchange.create()
    else:
        assert await exchange.create() == second

    requests = [auth.TLObject.read(BytesIO(call.args[0][20:])) for call in encrypt.call_args_list]
    before, after = requests
    assert before.retry_id == 0
    assert after.retry_id == int.from_bytes(sha1(first).digest()[:8], "little", signed=True)
    assert before.g_b != after.g_b
    assert exchange.invoke.await_count == 4


def test_rsa_pad_rejects_oversized_input() -> None:
    with pytest.raises(ValueError, match="144"):
        rsa.encrypt_padded(
            bytes(145),
            fingerprint=_MAIN_KEY,
        )
