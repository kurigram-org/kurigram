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
import logging
import time
from hashlib import sha1
from hmac import compare_digest
from io import BytesIO
from os import urandom
from typing import TYPE_CHECKING

import pyrogram
from pyrogram import raw, utils
from pyrogram.connection.connection import protocol_dc_id
from pyrogram.crypto import aes, prime, rsa
from pyrogram.errors import SecurityCheckMismatch
from pyrogram.raw.core import Int, Long, TLObject

if TYPE_CHECKING:
    from pyrogram.connection import Connection

log = logging.getLogger(__name__)


class Auth:
    MAX_RETRIES = 5
    MAX_DH_RETRIES = 3

    def __init__(
        self,
        client: pyrogram.Client,
        dc_id: int,
        server_address: str,
        port: int,
        test_mode: bool,
        *,
        is_cdn: bool = False,
    ):
        self.client = client
        self._is_cdn = is_cdn
        self.server_salt = 0
        self.dc_id = dc_id
        self.server_address = server_address
        self.port = port
        self.test_mode = test_mode
        self.ipv6 = client.ipv6
        self.proxy = client.proxy
        self.connection_factory = client.connection_factory
        self.protocol_factory = client.protocol_factory

        self.connection: Connection | None = None

    def _pick_fingerprint(self, offered: list[int]) -> int | None:
        if not self._is_cdn:
            return rsa.TEST_FINGERPRINT if self.test_mode else rsa.MAIN_FINGERPRINT

        # A CDN DC offers its own keys, not the main one. Without a CDN entry in the
        #  config, `get_dc_option` falls back to a media DC, which offers the main key.
        #  https://core.telegram.org/cdn
        return next(
            (fingerprint for fingerprint in offered if fingerprint in rsa.server_public_keys),
            None,
        )

    @staticmethod
    def pack(data: TLObject, server_time: float) -> bytes:
        body = data.write()
        return bytes(8) + Long(int(server_time * (2**32)) & ~0b11) + Int(len(body)) + body

    @staticmethod
    def unpack(b: BytesIO):
        b.seek(20)  # Skip auth_key_id (8), message_id (8) and message_length (4)
        return TLObject.read(b)

    async def invoke(self, data: TLObject):
        data = self.pack(data, server_time=self.client.server_time)
        await self.connection.send(data)
        response = BytesIO(await self.connection.recv())

        return self.unpack(response)

    @staticmethod
    def _check_nonce_hash(received: int, data: bytes) -> None:
        expected = sha1(data).digest()[-16:]
        SecurityCheckMismatch.check(
            compare_digest(received.to_bytes(16, "little", signed=True), expected),
            "new_nonce_hash",
        )

    @staticmethod
    def _read_dh_answer(
        answer: bytes, nonce: int, server_nonce: int
    ) -> raw.types.ServerDHInnerData:
        # https://core.telegram.org/mtproto/security_guidelines#checking-sha1-hash-values
        stream = BytesIO(answer)
        digest = stream.read(20)
        SecurityCheckMismatch.check(
            Int.read(stream, signed=False) == raw.types.ServerDHInnerData.ID,
            "Unexpected ServerDHInnerData constructor",
        )
        inner = raw.types.ServerDHInnerData.read(stream)
        end = stream.tell()
        # TL readers can return a value even when the last field was truncated.
        SecurityCheckMismatch.check(answer[20:end] == inner.write(), "ServerDHInnerData encoding")
        SecurityCheckMismatch.check(len(answer) - end < 16, "ServerDHInnerData padding")
        SecurityCheckMismatch.check(
            compare_digest(digest, sha1(answer[20:end]).digest()), "ServerDHInnerData SHA1"
        )
        SecurityCheckMismatch.check(inner.nonce == nonce, "ServerDHInnerData nonce")
        SecurityCheckMismatch.check(
            inner.server_nonce == server_nonce, "ServerDHInnerData server_nonce"
        )
        return inner

    async def _finish_dh(
        self,
        nonce: int,
        server_nonce: int,
        new_nonce: bytes,
        g: int,
        g_a: int,
        dh_prime: int,
        tmp_aes_key: bytes,
        tmp_aes_iv: bytes,
    ) -> bytes:
        # https://core.telegram.org/mtproto/auth_key (steps 7 to 9)
        retry_id = 0
        for _ in range(self.MAX_DH_RETRIES + 1):
            b = int.from_bytes(urandom(256), "big")
            g_b = pow(g, b, dh_prime)
            SecurityCheckMismatch.check(
                2 ** (2048 - 64) < g_b < dh_prime - 2 ** (2048 - 64),
                "2 ** (2048 - 64) < g_b < dh_prime - 2 ** (2048 - 64)",
            )
            data = raw.types.ClientDHInnerData(
                nonce=nonce,
                server_nonce=server_nonce,
                retry_id=retry_id,
                g_b=g_b.to_bytes(256, "big"),
            ).write()
            payload = sha1(data).digest() + data
            encrypted_data = aes.ige256_encrypt(
                payload + urandom(-len(payload) % 16), tmp_aes_key, tmp_aes_iv
            )
            response = await self.invoke(
                raw.functions.SetClientDHParams(
                    nonce=nonce, server_nonce=server_nonce, encrypted_data=encrypted_data
                )
            )
            if isinstance(response, raw.types.DhGenOk):
                tag, confirmation = b"\x01", response.new_nonce_hash1
            elif isinstance(response, raw.types.DhGenRetry):
                tag, confirmation = b"\x02", response.new_nonce_hash2
            elif isinstance(response, raw.types.DhGenFail):
                tag, confirmation = b"\x03", response.new_nonce_hash3
            else:
                raise SecurityCheckMismatch("Unexpected SetClientDHParams response")

            SecurityCheckMismatch.check(response.nonce == nonce, "SetClientDHParams nonce")
            SecurityCheckMismatch.check(
                response.server_nonce == server_nonce, "SetClientDHParams server_nonce"
            )
            auth_key = pow(g_a, b, dh_prime).to_bytes(256, "big")
            aux_hash = sha1(auth_key).digest()[:8]
            self._check_nonce_hash(confirmation, new_nonce + tag + aux_hash)

            if isinstance(response, raw.types.DhGenOk):
                return auth_key
            if isinstance(response, raw.types.DhGenFail):
                raise ConnectionError("Server rejected the auth key (DhGenFail)")

            retry_id = int.from_bytes(aux_hash, "little", signed=True)

        raise ConnectionError("DhGenRetry limit exceeded")

    async def create(self):
        """
        https://core.telegram.org/mtproto/auth_key
        https://core.telegram.org/mtproto/samples-auth_key
        """
        retries_left = self.MAX_RETRIES

        # The server may close the connection at any time, causing the auth key creation to fail.
        # If that happens, just try again up to MAX_RETRIES times.
        while True:
            self.connection = self.connection_factory(
                dc_id=self.dc_id,
                server_address=self.server_address,
                port=self.port,
                test_mode=self.test_mode,
                proxy=self.proxy,
                media=False,
                protocol_factory=self.protocol_factory,
            )

            try:
                log.info("Start creating a new auth key on DC%s", self.dc_id)

                await self.connection.connect()

                # Step 1; Step 2
                nonce = int.from_bytes(urandom(16), "little", signed=True)
                log.debug("Send req_pq: %s", nonce)
                res_pq = await self.invoke(raw.functions.ReqPqMulti(nonce=nonce))

                if not isinstance(res_pq, raw.types.ResPQ):
                    raise SecurityCheckMismatch("Unexpected ReqPqMulti response")

                SecurityCheckMismatch.check(res_pq.nonce == nonce, "ReqPqMulti nonce")
                log.debug("Got ResPq: %s", res_pq.server_nonce)
                log.debug(
                    "Server public key fingerprints: %s", res_pq.server_public_key_fingerprints
                )

                public_key_fingerprint = self._pick_fingerprint(
                    res_pq.server_public_key_fingerprints,
                )

                SecurityCheckMismatch.check(
                    public_key_fingerprint in res_pq.server_public_key_fingerprints,
                    "Server did not offer the expected RSA key fingerprint",
                )

                # Step 3
                pq = int.from_bytes(res_pq.pq, "big")
                log.debug("Start PQ factorization: %s", pq)
                start = time.time()
                g = prime.decompose(pq)
                p, q = sorted((g, pq // g))  # p < q
                log.debug("Done PQ factorization (%ss): %s %s", round(time.time() - start, 3), p, q)

                # Step 4
                server_nonce = res_pq.server_nonce
                new_nonce = int.from_bytes(urandom(32), "little", signed=True)

                data = raw.types.PQInnerDataDc(
                    pq=res_pq.pq,
                    p=p.to_bytes(4, "big"),
                    q=q.to_bytes(4, "big"),
                    nonce=nonce,
                    server_nonce=server_nonce,
                    new_nonce=new_nonce,
                    dc=protocol_dc_id(
                        self.dc_id,
                        test_mode=self.test_mode,
                        media=False,
                    ),
                ).write()

                encrypted_data = rsa.encrypt_padded(
                    data,
                    fingerprint=public_key_fingerprint,
                )

                # Step 5
                log.debug("Send req_DH_params")
                server_dh_params = await self.invoke(
                    raw.functions.ReqDHParams(
                        nonce=nonce,
                        server_nonce=server_nonce,
                        p=p.to_bytes(4, "big"),
                        q=q.to_bytes(4, "big"),
                        public_key_fingerprint=public_key_fingerprint,
                        encrypted_data=encrypted_data,
                    )
                )

                if not isinstance(
                    server_dh_params, (raw.types.ServerDHParamsOk, raw.types.ServerDHParamsFail)
                ):
                    raise SecurityCheckMismatch("Unexpected ReqDHParams response")
                SecurityCheckMismatch.check(nonce == server_dh_params.nonce, "ReqDHParams nonce")
                SecurityCheckMismatch.check(
                    server_nonce == server_dh_params.server_nonce, "ReqDHParams server_nonce"
                )
                new_nonce = new_nonce.to_bytes(32, "little", signed=True)
                if isinstance(server_dh_params, raw.types.ServerDHParamsFail):
                    self._check_nonce_hash(server_dh_params.new_nonce_hash, new_nonce)
                    raise ConnectionError("Server rejected DH parameters (ServerDHParamsFail)")

                encrypted_answer = server_dh_params.encrypted_answer
                SecurityCheckMismatch.check(
                    len(encrypted_answer) > 0 and len(encrypted_answer) % 16 == 0,
                    "ServerDHParamsOk encrypted_answer length",
                )
                server_nonce_bytes = server_nonce.to_bytes(16, "little", signed=True)

                tmp_aes_key = (
                    sha1(new_nonce + server_nonce_bytes).digest()
                    + sha1(server_nonce_bytes + new_nonce).digest()[:12]
                )

                tmp_aes_iv = (
                    sha1(server_nonce_bytes + new_nonce).digest()[12:]
                    + sha1(new_nonce + new_nonce).digest()
                    + new_nonce[:4]
                )

                answer_with_hash = aes.ige256_decrypt(encrypted_answer, tmp_aes_key, tmp_aes_iv)
                server_dh_inner_data = self._read_dh_answer(answer_with_hash, nonce, server_nonce)

                dh_prime = int.from_bytes(server_dh_inner_data.dh_prime, "big")
                delta_time = server_dh_inner_data.server_time - time.time()

                log.debug("Delta time: %s", round(delta_time, 3))

                # Step 6
                g = server_dh_inner_data.g
                g_a = int.from_bytes(server_dh_inner_data.g_a, "big")
                SecurityCheckMismatch.check(
                    dh_prime == prime.CURRENT_DH_PRIME, "dh_prime == prime.CURRENT_DH_PRIME"
                )
                log.debug("DH parameters check: OK")

                # https://core.telegram.org/mtproto/security_guidelines#g-a-and-g-b-validation
                SecurityCheckMismatch.check(1 < g < dh_prime - 1, "1 < g < dh_prime - 1")
                SecurityCheckMismatch.check(1 < g_a < dh_prime - 1, "1 < g_a < dh_prime - 1")
                SecurityCheckMismatch.check(
                    2 ** (2048 - 64) < g_a < dh_prime - 2 ** (2048 - 64),
                    "2 ** (2048 - 64) < g_a < dh_prime - 2 ** (2048 - 64)",
                )
                log.debug("g_a validation: OK")

                auth_key = await self._finish_dh(
                    nonce, server_nonce, new_nonce, g, g_a, dh_prime, tmp_aes_key, tmp_aes_iv
                )
                self.server_salt = int.from_bytes(
                    utils.xor(new_nonce[:8], server_nonce_bytes[:8]), "little", signed=True
                )
                self.client._server_time_offset = delta_time
                log.info("Done auth key exchange: DhGenOk")
            except (ConnectionError, SecurityCheckMismatch):
                raise
            except Exception as e:
                log.info("Retrying due to %s: %s", type(e).__name__, e)

                if retries_left:
                    retries_left -= 1
                else:
                    raise e

                await asyncio.sleep(1)
                continue
            else:
                return auth_key
            finally:
                await self.connection.close()
