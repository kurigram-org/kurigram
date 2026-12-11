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

"""Every Sphinx cross-reference in a docstring points at something that exists.

Sphinx does not fail on a target it cannot resolve: it renders the text as a plain literal
and carries on, so a dead reference looks almost right and nothing reports it.
"""

from __future__ import annotations as _annotations

import ast
import re
from dataclasses import dataclass
from re import Pattern
from typing import TYPE_CHECKING, Final

from tests.guards.name_resolution import (
    REPOSITORY_ROOT,
    generated_files,
    hand_written_files,
    resolves,
    source_of,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterable, Iterator

# `:obj:`Message`` and `:py:obj:`Message`` are the same role, the second one naming the
#  domain the first one inherits.
#  https://www.sphinx-doc.org/en/master/usage/domains/python.html#cross-referencing-python-objects
_CROSS_REFERENCE: Final[Pattern[str]] = re.compile(
    r":(?:py:)?(?:obj|class|meth|func|attr|data|mod|exc):`([^`]+)`"
)

_DOCUMENTED_NODES: Final[tuple[type, ...]] = (
    ast.Module,
    ast.ClassDef,
    ast.FunctionDef,
    ast.AsyncFunctionDef,
)

# A label is free text as often as it is a name, and prose is a suffix of nothing: a label
#  reading "send a message" over `pyrogram.Client.send_message` is correct Sphinx.
_LABEL_THAT_IS_A_PATH: Final[Pattern[str]] = re.compile(r"^[\w.]+(?:\(\))?$")


@dataclass(frozen=True)
class Reference:
    target: str
    path: pathlib.Path
    line: int
    label: str | None = None

    def __str__(self) -> str:
        body = self.target if self.label is None else f"{self.label} <{self.target}>"

        return f"{self.path.relative_to(REPOSITORY_ROOT)}:{self.line}: {body}"


def components(dotted: str) -> list[str]:
    """Split a dotted name the way Sphinx reads one, with the decoration taken off.

    A leading `~` prints the last component only and a leading `.` asks Sphinx to search;
    neither is part of the name. Trailing `()` marks a callable.
    """
    return dotted.strip().lstrip("~.").rstrip("()").split(".")


def references_in(text: str) -> Iterator[tuple[str | None, str]]:
    """Take the label and the target out of every cross-reference in `text`."""
    for body in _CROSS_REFERENCE.findall(text):
        # A reference is either a target with the text to print in front of it, or a bare
        #  target that is both at once. Sphinx tells them apart with `^(.+?)\s*(?<!\x00)<([^<]*?)>$`,
        #  so the split is at the last `<` and only when the body ends in `>`.
        #  https://github.com/sphinx-doc/sphinx/blob/cc7c6f435ad37bb12264f8118c8461b230e6830c/sphinx/util/nodes.py#L35
        if not body.endswith(">"):
            yield None, ".".join(components(body))
            continue

        label, _, target = body[:-1].rpartition("<")

        yield label.strip(), ".".join(components(target))


def label_agrees_with_target(label: str, *, target: str) -> bool:
    """A label written as a path names the tail of the target, or it names something else.

    Only the label decides whether this applies: prose is exempt, because a sentence is
    not a shortened name and cannot be a suffix of one.
    """
    if not _LABEL_THAT_IS_A_PATH.match(label):
        return True

    label_parts = components(label)

    return label_parts == components(target)[-len(label_parts) :]


def docstrings_of(path: pathlib.Path) -> Iterator[tuple[str, int]]:
    lines = source_of(path).splitlines()

    for node in ast.walk(ast.parse("\n".join(lines))):
        if not isinstance(node, _DOCUMENTED_NODES) or not ast.get_docstring(node):
            continue

        literal = node.body[0].value
        yield "\n".join(lines[literal.lineno - 1 : literal.end_lineno]), literal.lineno


def references_of(paths: Iterable[pathlib.Path]) -> list[Reference]:
    references: list[Reference] = []

    for path in paths:
        for docstring, first_line in docstrings_of(path):
            for offset, line in enumerate(docstring.splitlines()):
                for label, target in references_in(line):
                    reference = Reference(
                        target=target,
                        path=path,
                        line=first_line + offset,
                        label=label,
                    )
                    references.append(reference)

    return references


def test_every_cross_reference_in_a_docstring_resolves() -> None:
    """A docstring is rendered on whichever page includes it, so its targets are absolute.

    An unqualified target is resolved against the `currentmodule` of that page, which the
    docstring cannot see: `Client.forward_messages` links on a method page and dies on a
    type page.
    """
    references = references_of(hand_written_files())
    dead = sorted({str(one) for one in references if not resolves(one.target)})

    assert not dead, "{} cross-references point at nothing:\n{}".format(len(dead), "\n".join(dead))


def test_every_cross_reference_in_a_generated_docstring_resolves() -> None:
    """The compiler writes a target per TL type from one table, so a hole there is a dead link.

    The `raw` pages render these docstrings as they are, and a TL type with no module under
    `pyrogram.raw.base` (`FutureSalts` is hand-written in `pyrogram.raw.core`, `Object` is any
    TL object) is written as one unless the table names where it really lives.
    """
    references = references_of(generated_files())
    dead = sorted({str(one) for one in references if not resolves(one.target)})

    assert not dead, "{} cross-references point at nothing:\n{}".format(len(dead), "\n".join(dead))


def test_the_sweep_reads_the_docstrings_it_claims_to() -> None:
    """A regex that stopped matching would leave the tests above passing over nothing."""
    references = references_of(hand_written_files())
    targets: set[str] = {one.target for one in references}

    assert len(targets) > 500
    assert "pyrogram.types.Message" in targets
    assert any(one.path.name == "get_chat_history.py" for one in references)


def test_the_sweep_reads_the_generated_docstrings_it_claims_to() -> None:
    references = references_of(generated_files())
    targets: set[str] = {one.target for one in references}

    assert len(targets) > 500
    assert "pyrogram.raw.core.FutureSalts" in targets
    assert any(one.path.name == "get_future_salts.py" for one in references)


def test_a_target_that_does_not_exist_does_not_resolve() -> None:
    assert resolves("pyrogram.types.Message")
    assert resolves("pyrogram.Client.forward_messages")
    assert resolves("datetime.datetime")

    assert not resolves("pyrogram.types.Message.no_such_method")
    assert not resolves("pyrogram.types.NoSuchType")
    assert not resolves("Message.reply")


def test_every_label_that_looks_like_a_path_names_the_target_it_points_at() -> None:
    """`:obj:`Filters.regex <pyrogram.filters.regex>`` prints a name the link does not lead to.

    Sphinx prints the label and links the target without comparing them, so a label left
    behind by a rename reads as a working reference to a name that moved.
    """
    disagreeing = sorted(
        {
            str(one)
            for one in references_of(hand_written_files())
            if one.label is not None and not label_agrees_with_target(one.label, target=one.target)
        }
    )

    assert not disagreeing, "{} labels name something other than their target:\n{}".format(
        len(disagreeing),
        "\n".join(disagreeing),
    )


def test_a_label_is_checked_only_when_it_is_written_as_a_path() -> None:
    assert label_agrees_with_target("filters.regex", target="pyrogram.filters.regex")
    assert label_agrees_with_target("create()", target="pyrogram.filters.create")
    assert label_agrees_with_target("pyrogram.filters.regex", target="pyrogram.filters.regex")

    assert not label_agrees_with_target("Filters.regex", target="pyrogram.filters.regex")
    assert not label_agrees_with_target("types.Folder", target="pyrogram.types.Chat")
    assert not label_agrees_with_target("regex.filters", target="pyrogram.filters.regex")

    # Prose is exempt, whatever it says.
    assert label_agrees_with_target("send a message", target="pyrogram.Client.send_message")
    assert label_agrees_with_target("the chat itself", target="pyrogram.types.Chat")


def test_a_reference_carries_the_label_it_was_written_with() -> None:
    """The rule above passes over everything if the label stops being read."""
    assert list(references_in(":obj:`~pyrogram.types.Message`")) == [
        (None, "pyrogram.types.Message")
    ]
    assert list(references_in(":meth:`filters.create() <pyrogram.filters.create>`")) == [
        ("filters.create()", "pyrogram.filters.create")
    ]

    labelled = [one for one in references_of(hand_written_files()) if one.label is not None]

    assert labelled, "the explicit-title form is gone from the tree, and this rule with it"
