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

from pyrogram.crypto import rsa
from tests.unit.cdn import CDN_203_FINGERPRINT, CDN_203_PEM


def test_a_cdn_pem_key_reads_into_the_key_of_its_fingerprint() -> None:
    public_key = rsa.public_key_from_pem(CDN_203_PEM)

    assert public_key.fingerprint == CDN_203_FINGERPRINT
    assert public_key == rsa.server_public_keys[CDN_203_FINGERPRINT]


@pytest.mark.parametrize("fingerprint", list(rsa.server_public_keys))
def test_every_table_key_is_filed_under_its_own_fingerprint(fingerprint: int) -> None:
    assert rsa.server_public_keys[fingerprint].fingerprint == fingerprint


@pytest.mark.parametrize(
    "body",
    [
        pytest.param("AgEB", id="an-integer-where-a-sequence-belongs"),
        pytest.param("MA==", id="a-sequence-cut-before-its-length"),
        pytest.param("MAUCAwEA", id="an-integer-cut-short"),
        pytest.param("MAcCAQUCAgE=", id="an-exponent-cut-short"),
        pytest.param("MQYCAQUCAQM=", id="a-set-where-a-sequence-belongs"),
    ],
)
def test_a_pem_that_is_not_a_pkcs1_key_is_refused(body: str) -> None:
    with pytest.raises(ValueError, match="PKCS#1"):
        rsa.public_key_from_pem(
            f"-----BEGIN RSA PUBLIC KEY-----\n{body}\n-----END RSA PUBLIC KEY-----"
        )


def test_a_pem_key_with_a_short_sequence_header_is_read() -> None:
    public_key = rsa.public_key_from_pem(
        "-----BEGIN RSA PUBLIC KEY-----\nMAYCAQUCAQM=\n-----END RSA PUBLIC KEY-----"
    )

    assert public_key == rsa.PublicKey(
        m=5,
        e=3,
    )
