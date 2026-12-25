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

"""No `InputPeer` reaches a raw field typed `InputUser` or `InputChannel` unconverted.

`resolve_peer()` returns an `InputPeer*`, and a field of the schema typed `InputUser` or
`InputChannel` takes another constructor: `utils.get_input_user_or_channel()` converts one,
keeping the `*FromMessage` form of a `min` peer (https://core.telegram.org/api/min). The guard
reads the annotations `make api` writes on every raw constructor and follows each value into
such a field back through the names, lists and loops of its function. It does not follow a value
written into a dict passed on as `**kwargs`, or onto an attribute, so those conversions
(`MessageEntity.write()`, `HTML.parse()`) are covered by their own unit tests.
"""

from __future__ import annotations as _annotations

import ast
import inspect
import re
from typing import TYPE_CHECKING, Final

from pyrogram import raw
from tests.guards.name_resolution import (
    REPOSITORY_ROOT,
    hand_written_files,
    source_of,
)

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sequence

_TARGET_ANNOTATION: Final[re.Pattern[str]] = re.compile(r"\braw\.base\.Input(?:User|Channel)\b")

_CONVERSION: Final[str] = "get_input_user_or_channel"

# What hands out an `InputPeer`: the resolver itself and a constructor written by hand.
_PEER_SOURCES: Final[tuple[str, ...]] = ("resolve_peer(", "raw.types.InputPeer")

# A parameter annotated with one of these, a union member included, may hold an `InputPeer`.
_PEER_CLASSES: Final[tuple[str, ...]] = ("raw.base.InputPeer", "raw.types.InputPeer")


def target_fields(constructor: str) -> frozenset[str]:
    """Name the keywords of the raw `constructor` typed `InputUser`/`InputChannel`, lists too."""
    resolved = raw

    for part in constructor.removeprefix("raw.").split("."):
        if not hasattr(resolved, part):
            return frozenset()

        resolved = getattr(resolved, part)

    if not inspect.isclass(resolved):
        return frozenset()

    parameters = inspect.signature(resolved.__init__).parameters

    return frozenset(
        name
        for name, parameter in parameters.items()
        if _TARGET_ANNOTATION.search(str(parameter.annotation))
    )


def value_sources(function: ast.AST) -> dict[str, list[ast.expr]]:
    """Map every name of `function` to its annotation and to what it is bound from."""
    sources: dict[str, list[ast.expr]] = {}

    for node in ast.walk(function):
        if isinstance(node, ast.arg) and node.annotation:
            sources.setdefault(node.arg, []).append(node.annotation)

        if isinstance(node, ast.Assign):
            names = [target.id for target in node.targets if isinstance(target, ast.Name)]

            for name in names:
                sources.setdefault(name, []).append(node.value)

        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
            sources.setdefault(node.target.id, []).append(node.value)

        if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)) and isinstance(
            node.target,
            ast.Name,
        ):
            sources.setdefault(node.target.id, []).append(node.iter)

        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"append", "extend"}
            and isinstance(node.func.value, ast.Name)
        ):
            sources.setdefault(node.func.value.id, []).extend(node.args)

    return sources


def carries_a_peer(
    node: ast.expr,
    *,
    sources: Mapping[str, Sequence[ast.expr]],
    seen: frozenset[str] = frozenset(),
) -> bool:
    """Answer whether `node` evaluates to an unconverted `InputPeer`, or a collection of one."""
    if isinstance(node, ast.Call):
        if ast.unparse(node.func).endswith(_CONVERSION):
            return False

        text = ast.unparse(node)

        return _CONVERSION not in text and any(source in text for source in _PEER_SOURCES)

    if isinstance(node, ast.Name):
        if node.id in seen:
            return False

        return any(
            carries_a_peer(
                source,
                sources=sources,
                seen=seen | {node.id},
            )
            for source in sources.get(node.id, ())
        )

    if isinstance(node, ast.Attribute):
        return ast.unparse(node).startswith(_PEER_CLASSES)

    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        elements: list[ast.expr] = node.elts
    elif isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
        elements = [node.elt]
    elif isinstance(node, ast.IfExp):
        elements = [node.body, node.orelse]
    elif isinstance(node, ast.BoolOp):
        elements = node.values
    elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        elements = [node.left, node.right]
    elif isinstance(node, (ast.Await, ast.Starred, ast.Subscript)):
        elements = [node.value]
    else:
        return False

    return any(
        carries_a_peer(
            element,
            sources=sources,
            seen=seen,
        )
        for element in elements
    )


def unconverted_fields(
    tree: ast.Module,
    *,
    file: str,
) -> Generator[str]:
    found: set[tuple[int, str]] = set()

    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue

        sources = value_sources(function)

        for node in ast.walk(function):
            if not isinstance(node, ast.Call):
                continue

            constructor = ast.unparse(node.func)

            if not constructor.startswith("raw."):
                continue

            fields = target_fields(constructor)

            offending = [
                keyword
                for keyword in node.keywords
                if keyword.arg in fields and carries_a_peer(keyword.value, sources=sources)
            ]

            for keyword in offending:
                line = keyword.value.lineno

                found.add((line, f"{file}:{line}: {constructor}.{keyword.arg}"))

    for _, offender in sorted(found):
        yield offender


def test_no_input_peer_reaches_an_input_user_or_channel_field() -> None:
    offenders = [
        offender
        for path in hand_written_files()
        for offender in unconverted_fields(
            ast.parse(source_of(path)),
            file=str(path.relative_to(REPOSITORY_ROOT)),
        )
    ]

    assert offenders == []


def test_the_guard_follows_a_peer_through_names_lists_loops_and_annotations() -> None:
    source: str = (
        "async def method(self, chat_id, user_ids):\n"
        "    channel = await self.resolve_peer(chat_id)\n"
        "    users = []\n"
        "    for user_id in user_ids:\n"
        "        peer = await self.resolve_peer(user_id)\n"
        "        users.append(peer)\n"
        "    converted = utils.get_input_user_or_channel(channel)\n"
        "    raw.functions.channels.EditAdmin(channel=channel, user_id=converted, admin_rights=None)\n"
        "    raw.functions.users.GetUsers(id=users)\n"
        "    raw.functions.users.GetUsers(id=[raw.types.InputPeerSelf()])\n"
        "    raw.functions.users.GetUsers(id=[utils.get_input_user_or_channel(channel)])\n"
        "    raw.functions.channels.GetParticipant(channel=converted, participant=channel)\n"
        "def parse(peer: raw.base.Peer | raw.base.InputPeer):\n"
        "    raw.functions.users.GetUsers(id=[peer])\n"
    )

    found = list(unconverted_fields(ast.parse(source), file="probe.py"))

    assert found == [
        "probe.py:8: raw.functions.channels.EditAdmin.channel",
        "probe.py:9: raw.functions.users.GetUsers.id",
        "probe.py:10: raw.functions.users.GetUsers.id",
        "probe.py:14: raw.functions.users.GetUsers.id",
    ]
