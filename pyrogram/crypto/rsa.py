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

import base64
from dataclasses import dataclass
from hashlib import sha1
from io import BytesIO
from os import urandom
from typing import Final

from pyrogram import utils
from pyrogram.crypto import aes
from pyrogram.raw.core.primitives import Bytes


# Telegram's production and test keys for `RSA_PAD`, with signed TL fingerprints.
#  https://github.com/tdlib/td/blob/ba53e6aefe05047ca11c476bfad519c5d580e7d5/td/telegram/net/PublicRsaKeySharedMain.cpp#L21-L50
MAIN_FINGERPRINT: Final[int] = 0xD09D1D85DE64FD85 - (1 << 64)
TEST_FINGERPRINT: Final[int] = 0xB25898DF208D2603 - (1 << 64)

# Every integer here, an RSA number or a DER length, is big-endian.
_BIG_ENDIAN: Final[str] = "big"


# `m` and `e` are RSA's own names for the modulus and the public exponent, which is
#  what every reference and the comments on each key below call them.
@dataclass(frozen=True, slots=True)
class PublicKey:
    m: int
    e: int

    @property
    def fingerprint(self) -> int:
        """The low 64 bits of SHA1 over the key as the TL type `rsa_public_key n:bytes e:bytes`.

        https://core.telegram.org/mtproto/auth_key
        """
        serialized: bytes = Bytes(_unsigned_bytes(self.m)) + Bytes(_unsigned_bytes(self.e))
        return int.from_bytes(sha1(serialized).digest()[-8:], "little", signed=True)


def _unsigned_bytes(value: int) -> bytes:
    return value.to_bytes((value.bit_length() + 7) // 8, _BIG_ENDIAN)


def public_key_from_pem(pem: str) -> PublicKey:
    """Read an RSA public key in the PKCS#1 PEM form `help.getCdnConfig` returns."""
    body = "".join(line for line in pem.strip().splitlines() if not line.startswith("-----"))
    der = BytesIO(base64.b64decode(body))

    _read_der_header(der, tag=0x30)
    modulus = int.from_bytes(_read_exactly(der, size=_read_der_header(der, tag=0x02)), _BIG_ENDIAN)
    exponent = int.from_bytes(_read_exactly(der, size=_read_der_header(der, tag=0x02)), _BIG_ENDIAN)

    return PublicKey(
        m=modulus,
        e=exponent,
    )


def _read_der_header(
    der: BytesIO,
    *,
    tag: int,
) -> int:
    """Read one DER tag and length, and return the length."""
    if _read_exactly(der, size=1) != bytes([tag]):
        msg: str = "Not an RSA public key in PKCS#1 form"
        raise ValueError(msg)

    length = _read_exactly(der, size=1)[0]

    if length & 0x80:
        length = int.from_bytes(_read_exactly(der, size=length & 0x7F), _BIG_ENDIAN)

    return length


def _read_exactly(
    der: BytesIO,
    *,
    size: int,
) -> bytes:
    data = der.read(size)

    if len(data) != size:
        msg: str = "Not an RSA public key in PKCS#1 form: the data ends early"
        raise ValueError(msg)

    return data


# To get modulus and exponent:
#
# [RSA PUBLIC KEY]:
# grep -v -- - public.key | tr -d \\n | base64 -d | openssl asn1parse -inform DER -i
#
# [PUBLIC KEY]:
# openssl rsa -pubin -in key -text -noout

server_public_keys = {
    MAIN_FINGERPRINT: PublicKey(
        m=int(
            "E8BB3305C0B52C6CF2AFDF7637313489E63E05268E5BADB601AF417786472E5F"
            "93B85438968E20E6729A301C0AFC121BF7151F834436F7FDA680847A66BF64AC"
            "CEC78EE21C0B316F0EDAFE2F41908DA7BD1F4A5107638EEB67040ACE472A14F9"
            "0D9F7C2B7DEF99688BA3073ADB5750BB02964902A359FE745D8170E36876D4FD"
            "8A5D41B2A76CBFF9A13267EB9580B2D06D10357448D20D9DA2191CB5D8C93982"
            "961CDFDEDA629E37F1FB09A0722027696032FE61ED663DB7A37F6F263D370F69"
            "DB53A0DC0A1748BDAAFF6209D5645485E6E001D1953255757E4B8E42813347B1"
            "1DA6AB500FD0ACE7E6DFA3736199CCAF9397ED0745A427DCFA6CD67BCB1ACFF3",
            16,
        ),
        e=65537,
    ),
    TEST_FINGERPRINT: PublicKey(
        m=int(
            "C8C11D635691FAC091DD9489AEDCED2932AA8A0BCEFEF05FA800892D9B52ED03"
            "200865C9E97211CB2EE6C7AE96D3FB0E15AEFFD66019B44A08A240CFDD2868A8"
            "5E1F54D6FA5DEAA041F6941DDF302690D61DC476385C2FA655142353CB4E4B59"
            "F6E5B6584DB76FE8B1370263246C010C93D011014113EBDF987D093F9D37C2BE"
            "48352D69A1683F8F6E6C2167983C761E3AB169FDE5DAAA12123FA1BEAB621E4D"
            "A5935E9C198F82F35EAE583A99386D8110EA6BD1ABB0F568759F62694419EA5F"
            "69847C43462ABEF858B4CB5EDC84E7B9226CD7BD7E183AA974A712C079DDE85B"
            "9DC063B8A5C08E8F859C0EE5DCD824C7807F20153361A7F63CFD2A433A1BE7F5",
            16,
        ),
        e=65537,
    ),
    # -7395192255793472640
    0x995EFFD323B5DB80 - (1 << 64): PublicKey(  # CDN DC-121
        # -----BEGIN RSA PUBLIC KEY-----
        # MIIBCgKCAQEA4tWHcGJlElkxuxKQJwFjJaulmVHgdxNA3wgI2E8XbNnA88y51Xog
        # V5m8BEYuTSP4llXZY4ZSJW5VlFXnmsJT/hmjyeFqqTajyAW6nb9vwZX291QvqD/1
        # ZCFBy7TLvCM0lbNIEhcLMf33ZV8AetLAd+uRLF6QHosys5w0iJ7x+UbGwDxyfeic
        # 8EJJnsKaXrUOwRycMRN+V/zDySa0EYl1u1EB1MDX1/jIV1IQEbLvdBH4vsVTVEdW
        # KHlzOcFzT9qX/g8XibCPiHLJvqQb8hVibvs9NaANyClcBEt3mOucG1/46Lilkc/K
        # d4nlCcohk0jIHNp8symUzNWRPUGmTs3SPwIDAQAB
        # -----END RSA PUBLIC KEY-----
        int(
            "E2D587706265125931BB129027016325ABA59951E0771340DF0808D84F176CD9"
            "C0F3CCB9D57A205799BC04462E4D23F89655D9638652256E559455E79AC253FE"
            "19A3C9E16AA936A3C805BA9DBF6FC195F6F7542FA83FF5642141CBB4CBBC2334"
            "95B34812170B31FDF7655F007AD2C077EB912C5E901E8B32B39C34889EF1F946"
            "C6C03C727DE89CF042499EC29A5EB50EC11C9C31137E57FCC3C926B4118975BB"
            "5101D4C0D7D7F8C857521011B2EF7411F8BEC55354475628797339C1734FDA97"
            "FE0F1789B08F8872C9BEA41BF215626EFB3D35A00DC8295C044B7798EB9C1B5F"
            "F8E8B8A591CFCA7789E509CA219348C81CDA7CB32994CCD5913D41A64ECDD23F",
            16,
        ),  # Modulus
        int("010001", 16),  # Exponent
    ),
    # 2685959930972952888
    0x1254672538E935938 - (1 << 64): PublicKey(  # CDN DC-140
        # -----BEGIN RSA PUBLIC KEY-----
        # MIIBCgKCAQEAzuHVC7sE50Kho/yDVZtWnlmA5Bf/aM8KZY3WzS16w6w1sBqipj8o
        # gMGG7ULbGBtYmKEaI7IIJO6WM2m1MaXVnsqS8d7PaGAZiy8rSN3S7S2a8wp4RXZe
        # hs0JAXvZeIz45iByCMBfycbJKmSweYkesRUI7hUO8eQhmm/UYUEpJY7VOt0Iemiu
        # URSpqlRQ2FlcyHahYUNcvbICb4+/AP7coKBn6cB5FyzM7MCcKxbEKOx3Y3MUnbZq
        # q5pN6/eRazkegyrlp4kuJ94KsbRFHFX5Dx8uzjrO9wi8LF7gIgZu5DRMcmjXJKq6
        # rGZ2Z9cnrD8pVu1L2vcInd4K6ximZS2hbwIDAQAB
        # -----END RSA PUBLIC KEY-----
        int(
            "CEE1D50BBB04E742A1A3FC83559B569E5980E417FF68CF0A658DD6CD2D7AC3AC"
            "35B01AA2A63F2880C186ED42DB181B5898A11A23B20824EE963369B531A5D59E"
            "CA92F1DECF6860198B2F2B48DDD2ED2D9AF30A7845765E86CD09017BD9788CF8"
            "E6207208C05FC9C6C92A64B079891EB11508EE150EF1E4219A6FD4614129258E"
            "D53ADD087A68AE5114A9AA5450D8595CC876A161435CBDB2026F8FBF00FEDCA0"
            "A067E9C079172CCCECC09C2B16C428EC776373149DB66AAB9A4DEBF7916B391E"
            "832AE5A7892E27DE0AB1B4451C55F90F1F2ECE3ACEF708BC2C5EE022066EE434"
            "4C7268D724AABAAC667667D727AC3F2956ED4BDAF7089DDE0AEB18A6652DA16F",
            16,
        ),  # Modulus
        int("010001", 16),  # Exponent
    ),
    # -3997872768018684475
    0xC884B3E62D09E5C5 - (1 << 64): PublicKey(  # CDN DC-201
        # -----BEGIN RSA PUBLIC KEY-----
        # MIIBCgKCAQEAug6fETVb7NkXYYu5ueZuM0pqw1heuqUrZNYomQN0lS0o7i6mAWwb
        # 1/FiscFK+y4LQSSEx+oUzXAhjmll9fmb4e7PbUiXo8MuXO0Rj3e5416DXfTiOYGW
        # XlFRV0aQzu8agy1epKwkFDidnmy7g5rJJV0q1+3eR+Jk2OEc/B6lMAOv3fBU6xhE
        # ZByN9gqc6fvkNo13PQ8JYZUSGttzLlYy76uFmvFBhRsJU+LNQ2+bsTHwafSffVYl
        # Z2boJOblvqbRWe453CzssaSWywGXOQmWvVbEe7F8q1ki/s7S8BxYWrhSLJ6bsu9V
        # ZWnIHD9vB34QF8IABPRE93mhCOHBqJxSBQIDAQAB
        # -----END RSA PUBLIC KEY-----
        int(
            "BA0E9F11355BECD917618BB9B9E66E334A6AC3585EBAA52B64D628990374952D"
            "28EE2EA6016C1BD7F162B1C14AFB2E0B412484C7EA14CD70218E6965F5F99BE1"
            "EECF6D4897A3C32E5CED118F77B9E35E835DF4E23981965E5151574690CEEF1A"
            "832D5EA4AC2414389D9E6CBB839AC9255D2AD7EDDE47E264D8E11CFC1EA53003"
            "AFDDF054EB1844641C8DF60A9CE9FBE4368D773D0F096195121ADB732E5632EF"
            "AB859AF141851B0953E2CD436F9BB131F069F49F7D56256766E824E6E5BEA6D1"
            "59EE39DC2CECB1A496CB0197390996BD56C47BB17CAB5922FECED2F01C585AB8"
            "522C9E9BB2EF556569C81C3F6F077E1017C20004F444F779A108E1C1A89C5205",
            16,
        ),  # Modulus
        int("010001", 16),  # Exponent
    ),
    # -4960899639492471258
    0xBB27580FD5B01626 - (1 << 64): PublicKey(  # CDN DC-203
        # -----BEGIN RSA PUBLIC KEY-----
        # MIIBCgKCAQEAv/L6td+mj7Dl81NHfu+Xf1KNtvZPR1tS5xFqkiUson1u7D2ulK05
        # jM8HKvpV1o+1HPPqhaXhasvsX90u3TIHRQ0zuJKJxKAiZo3GK7phHozjAJ9VUFbO
        # 7jKAa5BTE9tXgA5ZwJAiQWb3U6ykwRzk3fFRe5WaW7xfVUiepxyWGdr1eecoWCfB
        # af1TCXfcS7vcyljNT03pwt2YyS5iXE5IB5wBB5yqSSm4GYtWWR67UjIsXBd77TRp
        # foLGpfOdUHxBz4ZSj8D76m1zlpID5J2pF6bH4+ZCz0SUpv3j7bE8WFlvgMfwEPhw
        # xMYidRGayq9YlLlYd4D+Yoq0U6jS3MWTRQIDAQAB
        # -----END RSA PUBLIC KEY-----
        int(
            "BFF2FAB5DFA68FB0E5F353477EEF977F528DB6F64F475B52E7116A92252CA27D"
            "6EEC3DAE94AD398CCF072AFA55D68FB51CF3EA85A5E16ACBEC5FDD2EDD320745"
            "0D33B89289C4A022668DC62BBA611E8CE3009F555056CEEE32806B905313DB57"
            "800E59C090224166F753ACA4C11CE4DDF1517B959A5BBC5F55489EA71C9619DA"
            "F579E7285827C169FD530977DC4BBBDCCA58CD4F4DE9C2DD98C92E625C4E4807"
            "9C01079CAA4929B8198B56591EBB52322C5C177BED34697E82C6A5F39D507C41"
            "CF86528FC0FBEA6D73969203E49DA917A6C7E3E642CF4494A6FDE3EDB13C5859"
            "6F80C7F010F870C4C62275119ACAAF5894B9587780FE628AB453A8D2DCC59345",
            16,
        ),  # Modulus
        int("010001", 16),  # Exponent
    ),
}


def encrypt(data: bytes, fingerprint: int) -> bytes:
    return pow(
        int.from_bytes(data, _BIG_ENDIAN),
        server_public_keys[fingerprint].e,
        server_public_keys[fingerprint].m,
    ).to_bytes(256, _BIG_ENDIAN)


def encrypt_padded(
    data: bytes,
    *,
    fingerprint: int,
) -> bytes:
    """Apply MTProto RSA_PAD to serialized inner data for req_DH_params.

    https://core.telegram.org/mtproto/auth_key (step 4.1)
    """
    if len(data) > 144:
        msg: str = "RSA_PAD input must be at most 144 bytes"
        raise ValueError(msg)

    modulus = server_public_keys[fingerprint].m
    padded: bytes = data + urandom(192 - len(data))

    while True:
        temp_key = urandom(32)
        data_with_hash: bytes = padded[::-1] + utils.sha256(temp_key + padded)
        encrypted = aes.ige256_encrypt(data_with_hash, temp_key, bytes(32))
        block: bytes = utils.xor(temp_key, utils.sha256(encrypted)) + encrypted

        if int.from_bytes(block, _BIG_ENDIAN) < modulus:
            return encrypt(block, fingerprint)
