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

import re
from dataclasses import dataclass
from datetime import datetime
from importlib import import_module
from pathlib import Path
from re import Pattern
from typing import TYPE_CHECKING, Final

from pyrogram import raw

from .exceptions.all import exceptions

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject

STRING_PARAMETER_PREFIXES: Final[tuple[str, ...]] = (
    "APNS_VERIFY_CHECK_",
    "INTEGRITY_CHECK_CLASSIC_",
    "RECAPTCHA_CHECK_",
)
PARAMETER: Final[Pattern[str]] = re.compile(r"_(\d+)")

# Canonical: `compiler/errors/compiler.py`, which writes one row per code keyed `"_"`, holding the
# name of the category class that code's errors subclass: `BadRequest` for 400, `Forbidden` for
# 403. It is what an error whose message is not in the table falls back to.
CATEGORY: Final[str] = "_"


@dataclass(frozen=True)
class _MessageParts:
    error_id: str
    value: str | None


def _split_error_message(error_message: str) -> _MessageParts:
    # The three verification errors are the only ones whose parameters are a string rather than a
    # number, so `PARAMETER` rewrites part of the payload and yields an id that matches no table
    # row: the caller gets a bare `Forbidden` instead of the error itself, and every occurrence
    # appends a line to `unknown_errors.txt`.
    #
    # Reproduce, without the loop below:
    #     RPCError.raise_it(
    #         raw.types.RpcError(
    #             error_code=403,
    #             error_message="RECAPTCHA_CHECK_signup__6LdcABcDEFghIJKlmnOP"
    #         ),
    #         raw.functions.auth.SendCode
    #     )
    #
    #     pyrogram.errors.exceptions.forbidden_403.Forbidden: Telegram says: [403 Forbidden]
    #     - [403 RECAPTCHA_CHECK_signup__6LdcABcDEFghIJKlmnOP] (caused by "auth.SendCode")
    #
    # TDLib splits the same three prefixes off before anything else looks at the message:
    # https://github.com/tdlib/td/blob/022d60202e446ad1287b9fb68e687c8a0760788b/td/telegram/net/NetQueryDispatcher.cpp#L112-L146
    for prefix in STRING_PARAMETER_PREFIXES:
        if error_message.startswith(prefix):
            return _MessageParts(error_id=f"{prefix}X", value=error_message[len(prefix) :])

    match = PARAMETER.search(error_message)
    if match is None:
        return _MessageParts(error_id=error_message, value=None)

    # The tables spell a parameter as `_X`, so the id of a message is the message with its numbers
    # blanked out: `FLOOD_WAIT_42` is listed as `FLOOD_WAIT_X`. `sub()` rather than the first match
    # alone, because the id is the shape of the whole message; no table id carries more than one
    # parameter, which is why the single `search()` above is enough to read the value back.
    return _MessageParts(error_id=PARAMETER.sub("_X", error_message), value=match.group(1))


def _wire_text(rpc_error: raw.types.RpcError) -> str:
    # The sign belongs to the transport, so the lookup in `raise_it` drops it and the text does too.
    return f"[{abs(rpc_error.error_code)} {rpc_error.error_message}]"


class RPCError(Exception):
    ID: str | None = None
    CODE: int | None = None
    NAME: str | None = None
    MESSAGE: str = "{value}"
    VALUE_NAME: str = "value"

    parameter: int | str | None
    """
    ``int`` | ``str`` | ``None``: What Telegram embedded in the message of a known error: the
    number ``FLOOD_WAIT_42`` carries, or the text after one of the verification prefixes.
    ``None`` when the message carries no parameter, and on every unknown error.

    On an error the library raises itself rather than reading off the wire, the identifier the
    call was made with: :meth:`~pyrogram.Client.get_user` raises ``PeerIdInvalid(value=42)``
    for an id that belongs to no user, and ``42`` is what names it here. A string of digits comes
    back as ``int``, as it does off the wire: ``"15550100"`` reads ``15550100``.
    """

    raw: raw.types.RpcError | None
    """
    :obj:`~pyrogram.raw.types.RpcError` | ``None``: The error exactly as it came off the wire, kept
    for every error :meth:`raise_it` raises. On a known error it is the only record of the message
    Telegram sent, since ``ID`` blanks the parameter out and ``FLOOD_WAIT_42`` is nowhere else.
    ``None`` on an error built by hand without one.
    """

    is_unknown: bool
    """
    ``bool``: Whether nothing could name this error, because its code or its message is not in the
    tables this version was generated from. Such an error carries no ``parameter``, so ``value``
    reads ``raw_text`` instead.
    """

    def __init__(
        self,
        value: int | str | raw.types.RpcError | None = None,
        rpc_name: str | None = None,
        is_unknown: bool = False,
        is_signed: bool = False,
        raw_error: raw.types.RpcError | None = None,
    ):
        code = f"-{self.CODE}" if is_signed else self.CODE
        name = self.ID or self.NAME
        description = self.MESSAGE.format(**{self.VALUE_NAME: value})
        caused_by = f' (caused by "{rpc_name}")' if rpc_name else ""
        message = f"Telegram says: [{code} {name}] - {description}{caused_by}"

        super().__init__(message)

        if is_unknown:
            with Path("unknown_errors.txt").open("a", encoding="utf-8") as unknown_errors:
                unknown_errors.write(f"{datetime.now()}\t{value}\t{rpc_name}\n")

        # Handing the whole `RpcError` over as `value` is how `raw_error` was passed before it
        #  existed, and it names the error no better than an unknown code does.
        if isinstance(value, raw.types.RpcError):
            self.raw = value
            self.is_unknown = True
        else:
            self.raw = raw_error
            self.is_unknown = is_unknown

        if self.is_unknown:
            self.parameter = None
        # `isdecimal()`, not `isdigit()`: the latter is true for "²" too, and `int("²")` raises.
        elif isinstance(value, str) and value.isdecimal():
            self.parameter = int(value)
        else:
            self.parameter = value

    @property
    def raw_text(self) -> str | None:
        """
        ``str`` | ``None``: The ``raw`` error written the way it travels, ``[code message]`` with
        the code unsigned. ``None`` when there is no ``raw`` error to write.
        """
        return None if self.raw is None else _wire_text(self.raw)

    @property
    def value(self) -> int | str | None:
        """
        ``int`` | ``str`` | ``None``: The ``parameter`` of a known error, and the ``raw_text`` of one
        nothing could name.
        """
        return self.raw_text if self.is_unknown else self.parameter

    @staticmethod
    def raise_it(rpc_error: raw.types.RpcError, rpc_type: type[TLObject]):
        error_code = rpc_error.error_code
        is_signed = error_code < 0
        error_message = rpc_error.error_message
        rpc_name = ".".join(rpc_type.QUALNAME.split(".")[1:])

        if is_signed:
            error_code = -error_code

        # An unknown error has no parameter to render, so its message is the whole wire text.
        raw_text = _wire_text(rpc_error)

        if error_code not in exceptions:
            raise UnknownError(
                value=raw_text,
                rpc_name=rpc_name,
                is_unknown=True,
                is_signed=is_signed,
                raw_error=rpc_error,
            )

        errors = import_module("pyrogram.errors")

        parts = _split_error_message(error_message)
        if parts.error_id not in exceptions[error_code]:
            error_type = getattr(errors, exceptions[error_code][CATEGORY])

            raise error_type(
                value=raw_text,
                rpc_name=rpc_name,
                is_unknown=True,
                is_signed=is_signed,
                raw_error=rpc_error,
            )

        error_type = getattr(errors, exceptions[error_code][parts.error_id])

        raise error_type(
            value=parts.value,
            rpc_name=rpc_name,
            is_unknown=False,
            is_signed=is_signed,
            raw_error=rpc_error,
        )


class UnknownError(RPCError):
    CODE = 520
    """:obj:`int`: Error code"""
    NAME = "Unknown error"
