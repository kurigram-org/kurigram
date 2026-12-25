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

"""A CDN DC and the media DC redirecting to it, shared by every test of the CDN path."""

from __future__ import annotations as _annotations

from hashlib import sha256
from typing import Final
from unittest.mock import AsyncMock

from pyrogram import raw
from pyrogram.crypto import aes
from pyrogram.errors import FileTokenInvalid, RequestTokenInvalid

# The DC 203 key from a real `help.getCdnConfig` answer.
CDN_203_PEM: Final[str] = """-----BEGIN RSA PUBLIC KEY-----
MIIBCgKCAQEAv/L6td+mj7Dl81NHfu+Xf1KNtvZPR1tS5xFqkiUson1u7D2ulK05
jM8HKvpV1o+1HPPqhaXhasvsX90u3TIHRQ0zuJKJxKAiZo3GK7phHozjAJ9VUFbO
7jKAa5BTE9tXgA5ZwJAiQWb3U6ykwRzk3fFRe5WaW7xfVUiepxyWGdr1eecoWCfB
af1TCXfcS7vcyljNT03pwt2YyS5iXE5IB5wBB5yqSSm4GYtWWR67UjIsXBd77TRp
foLGpfOdUHxBz4ZSj8D76m1zlpID5J2pF6bH4+ZCz0SUpv3j7bE8WFlvgMfwEPhw
xMYidRGayq9YlLlYd4D+Yoq0U6jS3MWTRQIDAQAB
-----END RSA PUBLIC KEY-----"""

CDN_203_FINGERPRINT: Final[int] = -4960899639492471258

_CDN_KEY: Final[bytes] = bytes(range(32))
_CDN_IV: Final[bytes] = bytes(range(16, 32))
_CHUNK_SIZE: Final[int] = 1024 * 1024

# The fake hashes a file in parts of 128 KiB.
CDN_HASH_PART: Final[int] = 128 * 1024


def cdn_config_with_203() -> raw.types.CdnConfig:
    return raw.types.CdnConfig(
        public_keys=[
            raw.types.CdnPublicKey(
                dc_id=203,
                public_key=CDN_203_PEM,
            ),
        ],
    )


class CdnNetwork:
    """A media DC that redirects to CDN DC 203, and that CDN DC serving `payload` encrypted."""

    def __init__(
        self,
        payload: bytes,
        *,
        corrupt: bool = False,
        hashes_per_answer: int | None = None,
        token_invalid_at: int | None = None,
        reupload_first: bool = False,
        stale_request_token: bool = False,
        hash_token_invalid: bool = False,
    ) -> None:
        self._payload = payload

        # Flips one bit of byte 131077, in the second hashed part, after encryption.
        self._corrupt = corrupt

        # Answers `upload.getCdnFileHashes` with at most this many hashes.
        self._hashes_per_answer = hashes_per_answer

        # The CDN DC answers `FILE_TOKEN_INVALID` from this byte offset on.
        self._token_invalid_at = token_invalid_at

        # The CDN DC asks for a reupload first.
        self._reupload_pending = reupload_first or stale_request_token

        # The file's DC answers every reupload with `REQUEST_TOKEN_INVALID`.
        self._stale_request_token = stale_request_token

        # The file's DC answers `upload.getCdnFileHashes` with `FILE_TOKEN_INVALID`.
        self._hash_token_invalid = hash_token_invalid

        self._file_requests: list[raw.functions.upload.GetFile] = []
        self._hash_requests: int = 0

    @property
    def file_requests(self) -> list[raw.functions.upload.GetFile]:
        return self._file_requests

    @property
    def hash_requests(self) -> int:
        return self._hash_requests

    def _hashes(self, offset: int) -> list[raw.types.FileHash]:
        part_offsets = range(
            offset,
            min(offset + _CHUNK_SIZE, len(self._payload)),
            CDN_HASH_PART,
        )

        hashes = [
            raw.types.FileHash(
                offset=part_offset,
                limit=CDN_HASH_PART,
                hash=sha256(self._payload[part_offset : part_offset + CDN_HASH_PART]).digest(),
            )
            for part_offset in part_offsets
        ]

        return hashes[: self._hashes_per_answer]

    async def get_session(
        self,
        dc_id: int,
        *,
        is_media: bool = False,
        is_cdn: bool = False,
        temporary: bool = False,
    ) -> AsyncMock:
        opened = AsyncMock()
        opened.invoke.side_effect = self._cdn_answer if is_cdn else self._media_answer
        return opened

    async def _media_answer(
        self,
        query: raw.functions.upload.GetFile
        | raw.functions.upload.GetCdnFileHashes
        | raw.functions.upload.ReuploadCdnFile,
        *,
        sleep_threshold: int = 0,
    ) -> raw.types.upload.File | raw.types.upload.FileCdnRedirect | list[raw.types.FileHash]:
        if isinstance(query, raw.functions.upload.ReuploadCdnFile):
            if self._stale_request_token:
                raise RequestTokenInvalid

            self._reupload_pending: bool = False
            return self._hashes(0)

        if isinstance(query, raw.functions.upload.GetFile) and not query.cdn_supported:
            self._file_requests.append(query)

            return raw.types.upload.File(
                type=raw.types.storage.FileUnknown(),
                mtime=0,
                bytes=self._payload[query.offset : query.offset + query.limit],
            )

        if isinstance(query, raw.functions.upload.GetFile):
            self._file_requests.append(query)

            return raw.types.upload.FileCdnRedirect(
                dc_id=203,
                file_token=b"token",
                encryption_key=_CDN_KEY,
                encryption_iv=_CDN_IV,
                # A file the CDN DC does not hold yet comes with no hashes.
                file_hashes=[] if self._reupload_pending else self._hashes(0),
            )

        self._hash_requests += 1

        if self._hash_token_invalid:
            raise FileTokenInvalid

        return self._hashes(query.offset)

    async def _cdn_answer(
        self,
        query: raw.functions.upload.GetCdnFile,
    ) -> raw.types.upload.CdnFile | raw.types.upload.CdnFileReuploadNeeded:
        if self._reupload_pending:
            return raw.types.upload.CdnFileReuploadNeeded(request_token=b"request")

        if self._token_invalid_at is not None and query.offset >= self._token_invalid_at:
            raise FileTokenInvalid

        chunk_iv = bytearray(_CDN_IV[:-4] + (query.offset // 16).to_bytes(4, "big"))
        chunk = self._payload[query.offset : query.offset + query.limit]
        encrypted = aes.ctr256_encrypt(chunk, _CDN_KEY, chunk_iv)

        if self._corrupt and query.offset == 0:
            encrypted = encrypted[:131077] + bytes([encrypted[131077] ^ 1]) + encrypted[131078:]

        return raw.types.upload.CdnFile(bytes=encrypted)
