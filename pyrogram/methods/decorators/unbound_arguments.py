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

from dataclasses import dataclass
from collections.abc import Sequence

from pyrogram.filters import Filter


@dataclass(frozen=True)
class UnboundArguments:
    filters: Filter | None
    group: int


def unbound_arguments(
    receiver: Filter | None,
    *,
    filters: Filter | int | None,
    group: int,
) -> UnboundArguments:
    """Read what `@Client.on_*(...)` was given, whichever way it was written.

    The decorator is a method, so an unbound call shifts every positional argument one
    slot to the left: the filter lands in `self` and the group in `filters`. A call by
    keyword shifts nothing, and the two forms have to be told apart before either is read.
    """
    if isinstance(filters, int):
        return UnboundArguments(filters=receiver, group=filters)

    return UnboundArguments(
        filters=receiver if isinstance(receiver, Filter) else filters,
        group=group,
    )


ExceptionsType = Exception | Sequence[Exception] | None


@dataclass(frozen=True)
class UnboundErrorArguments:
    exceptions: ExceptionsType
    filters: Filter | None
    group: int


def unbound_error_arguments(
    receiver: ExceptionsType,
    *,
    exceptions: ExceptionsType | Filter,
    filters: Filter | int | None,
    group: int,
) -> UnboundErrorArguments:
    """Read what `@Client.on_error(...)` was given, whichever way it was written.

    `on_error` takes one argument more than its siblings, so an unbound call leaves the
    exceptions in `self`, the filter in `exceptions` and the group in `filters`.
    """
    if receiver is None:
        return UnboundErrorArguments(
            exceptions=exceptions,
            filters=filters if isinstance(filters, Filter) else None,
            group=group,
        )

    if isinstance(exceptions, Filter):
        return UnboundErrorArguments(
            exceptions=receiver,
            filters=exceptions,
            group=filters if isinstance(filters, int) else group,
        )

    return UnboundErrorArguments(
        exceptions=receiver,
        filters=filters if isinstance(filters, Filter) else None,
        group=group,
    )
