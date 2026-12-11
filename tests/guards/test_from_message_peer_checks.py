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

"""No `isinstance` check accepts a user or channel peer without its `*FromMessage` form.

`resolve_peer()` returns `InputPeerUserFromMessage` and `InputPeerChannelFromMessage` for a
`min` peer (https://core.telegram.org/api/min), so a check naming only `InputPeerUser` or
`InputPeerChannel` sends that peer down the wrong branch. `utils.PEERS_WITH_A_USER_ID` and
`utils.PEERS_WITH_A_CHANNEL_ID` hold both forms.
"""

from __future__ import annotations as _annotations

import ast
from typing import TYPE_CHECKING, Final

from tests.guards.name_resolution import (
    PACKAGE_ROOT,
    REPOSITORY_ROOT,
    hand_written_files,
    source_of,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Generator

# Where the tuples themselves are declared.
_EXEMPT: Final[pathlib.Path] = PACKAGE_ROOT / "utils" / "peers.py"

_FROM_MESSAGE_FORM: Final[dict[str, str]] = {
    "InputPeerUser": "InputPeerUserFromMessage",
    "InputPeerChannel": "InputPeerChannelFromMessage",
}


def checked_classes(node: ast.expr) -> set[str]:
    if isinstance(node, ast.Tuple):
        return {name for element in node.elts for name in checked_classes(element)}

    if isinstance(node, ast.Attribute):
        return {node.attr}

    if isinstance(node, ast.Name):
        return {node.id}

    return set()


def checks_missing_a_form(
    tree: ast.Module,
    *,
    file: str,
) -> Generator[str]:
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "isinstance"
            and len(node.args) == 2
        ):
            continue

        classes = checked_classes(node.args[1])

        for plain, from_message in _FROM_MESSAGE_FORM.items():
            if plain in classes and from_message not in classes:
                yield f"{file}:{node.lineno}: {plain} without {from_message}"


def test_every_peer_check_accepts_the_from_message_form() -> None:
    offenders = [
        offender
        for path in hand_written_files()
        if path != _EXEMPT
        for offender in checks_missing_a_form(
            ast.parse(source_of(path)),
            file=str(path.relative_to(REPOSITORY_ROOT)),
        )
    ]

    assert offenders == []


def test_the_sweep_reports_a_check_missing_the_from_message_form() -> None:
    source: str = (
        "isinstance(peer, raw.types.InputPeerChannel)\n"
        "isinstance(peer, (raw.types.InputPeerUser, raw.types.InputPeerUserFromMessage))\n"
        "isinstance(peer, (raw.types.InputPeerChat, raw.types.InputPeerUser))\n"
    )

    found = list(checks_missing_a_form(ast.parse(source), file="probe.py"))

    assert found == [
        "probe.py:1: InputPeerChannel without InputPeerChannelFromMessage",
        "probe.py:3: InputPeerUser without InputPeerUserFromMessage",
    ]
