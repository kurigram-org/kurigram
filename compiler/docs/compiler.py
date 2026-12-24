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

import ast
import inspect
import os
import re
import sys
from collections import defaultdict
from contextlib import contextmanager
from io import StringIO
from dataclasses import dataclass
from pathlib import Path
from string import Formatter
from typing import Literal

HOME = "compiler/docs"
DESTINATION = "docs/source/telegram"
PYROGRAM_API_DEST = "docs/source/api"

FUNCTIONS_PATH = "pyrogram/raw/functions"
TYPES_PATH = "pyrogram/raw/types"
BASE_PATH = "pyrogram/raw/base"

FUNCTIONS_BASE = "functions"
TYPES_BASE = "types"
BASE_BASE = "base"


def snek(s: str):
    s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", s)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()


def _names_constructors(node: ast.expr) -> bool:
    """Whether the expression is a `raw.types.X` reference, or several of them joined by `|`."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _names_constructors(node.left) and _names_constructors(node.right)

    return isinstance(node, ast.Attribute)


def _extract_union_name(node: ast.AST) -> str | None:
    """Extract the name of a variable that is assigned the constructors of a base type.

    :param node: The AST node to extract the variable name from.
    :return: The variable name if it is assigned constructors, otherwise None.

    A base type with a single constructor is assigned that constructor on its own, so the
    one-member case is a bare attribute rather than a `|` chain.

    >>> import ast
    >>> parsed_ast = ast.parse("User = raw.types.UserEmpty | raw.types.User")
    >>> _extract_union_name(parsed_ast.body[0])
    'User'
    >>> _extract_union_name(ast.parse("User = raw.types.UserEmpty").body[0])
    'User'
    """

    if isinstance(node, ast.Assign) and _names_constructors(node.value):
        if isinstance(node.targets[0], ast.Name):
            return node.targets[0].id  # Variable name


def _extract_class_name(node: ast.AST) -> str | None:
    """Extract the name of a class.

    :param node: The AST node to extract the class name from.
    :return: The class name if it is a class, otherwise None.

    >>> import ast
    >>> parsed_ast = ast.parse("class User: pass")
    >>> _extract_class_name(parsed_ast.body[0])
    'User'
    """

    if isinstance(node, ast.ClassDef):
        return node.name  # Class name


NodeType = Literal["class", "union"]


@dataclass
class NodeInfo:
    name: str
    type: NodeType


def parse_node_info(node: ast.AST) -> NodeInfo | None:
    """Parse an AST node and extract the class or variable name."""
    class_name = _extract_class_name(node)
    if class_name:
        return NodeInfo(name=class_name, type="class")

    union_name = _extract_union_name(node)
    if union_name:
        return NodeInfo(name=union_name, type="union")

    return None


class GeneratedPages:
    def __init__(self):
        self.pages: dict[Path, str] = {}

    @contextmanager
    def open(self, path: str):
        with StringIO() as buffer:
            yield buffer
            self.pages[Path(path)] = buffer.getvalue()

    def save(self):
        for path, content in self.pages.items():
            data = content.encode("utf-8")
            if path.exists() and path.read_bytes() == data:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def generate(
    source_path: str, *, pages: GeneratedPages, base: str, page_template: str, toctree: str
) -> None:
    all_entities = {}

    def build(path, level=0):
        last = path.split("/")[-1]

        for i in os.listdir(path):
            try:
                if not i.startswith("__"):
                    build("/".join([path, i]), level=level + 1)
            except NotADirectoryError:
                with open(path + "/" + i, encoding="utf-8") as f:
                    p = ast.parse(f.read())

                for node in ast.walk(p):
                    node_info = parse_node_info(node)
                    if node_info:
                        break
                else:
                    continue

                full_path: str = (
                    os.path.basename(path) + "/" + snek(node_info.name).replace("_", "-") + ".rst"
                )

                if level:
                    full_path = base + "/" + full_path

                namespace = path.split("/")[-1]
                if namespace in ["base", "types", "functions"]:
                    namespace = ""

                full_name = f"{(namespace + '.') if namespace else ''}{node_info.name}"

                with pages.open(DESTINATION + "/" + full_path) as f:
                    title_markup = "=" * len(full_name)
                    full_class_path = "pyrogram.raw.{}".format(
                        ".".join(full_path.split("/")[:-1]) + "." + node_info.name
                    )

                    if node_info.type == "class":
                        directive_type = "autoclass"
                        directive_suffix = "()"
                        directive_option = "members"
                    elif node_info.type == "union":
                        directive_type = "autodata"
                        directive_suffix = ""
                        directive_option = "annotation"
                    else:
                        # The `NotADirectoryError` this block handles is directory-walk
                        #  control flow, not the cause of a bad node type: drop it from
                        #  the exception chain.
                        raise ValueError(f"Unknown node type: `{node_info.type}`") from None

                    f.write(
                        page_template.format(
                            title=full_name,
                            title_markup=title_markup,
                            directive_type=directive_type,
                            full_class_path=full_class_path,
                            directive_suffix=directive_suffix,
                            directive_option=directive_option,
                        )
                    )

                if last not in all_entities:
                    all_entities[last] = []

                all_entities[last].append(node_info.name)

    build(source_path)

    for k, v in sorted(all_entities.items()):
        entities = []

        for i in sorted(v):
            entities.append(f"{i} <{snek(i).replace('_', '-')}>")

        if k != base:
            inner_path = base + "/" + k + "/index" + ".rst"
            module = f"pyrogram.raw.{base}.{k}"
        else:
            for i in sorted(all_entities, reverse=True):
                if i != base:
                    entities.insert(0, f"{i}/index")

            inner_path = base + "/index" + ".rst"
            module = f"pyrogram.raw.{base}"

        with pages.open(DESTINATION + "/" + inner_path) as f:
            title = k

            if k == base:
                f.write(":tocdepth: 1\n\n")
                title = "Raw " + k

            f.write(
                toctree.format(
                    title=title.title(),
                    title_markup="=" * len(title),
                    module=module,
                    entities="\n    ".join(entities),
                )
            )

            f.write("\n")


def pyrogram_api(pages: GeneratedPages):
    import pyrogram  # noqa: PLC0415 - Raw API modules are required only when generating docs.

    methods = defaultdict(list)
    decorators: list[str] = []
    for name, method in inspect.getmembers(pyrogram.Client, inspect.isfunction):
        if name.startswith("_"):
            continue

        if method.__module__ == pyrogram.Client.__module__ and method.__doc__:
            methods["utilities"].append(name)
        elif method.__module__.startswith("pyrogram.methods."):
            category = method.__module__.split(".")[2]
            if category == "decorators":
                decorators.append(name)
            else:
                methods["authorization" if category == "auth" else category].append(name)

    functions = sorted(
        (name for name in pyrogram.__all__ if inspect.isfunction(getattr(pyrogram, name))),
        reverse=True,
    )

    root = PYROGRAM_API_DEST + "/methods"

    with open(HOME + "/template/methods.rst", encoding="utf-8") as f:
        template = f.read()

    with pages.open(root + "/index.rst") as f:
        entries = {
            category: "\n    ".join(f"{name} <{name}>" for name in names)
            for category, names in methods.items()
        }
        fields = {field for _, field, _, _ in Formatter().parse(template) if field}
        fmt_keys = {field: entries.get(field, "") for field in fields}
        fmt_keys["functions"] = "\n    ".join(functions)

        for names in methods.values():
            for name in names:
                write_api_page(
                    pages, root, name, f"{name}()", f".. automethod:: pyrogram.Client.{name}()"
                )

        for name in functions:
            write_api_page(pages, root, name, f"{name}()", f".. autofunction:: pyrogram.{name}()")

        f.write(template.format(**fmt_keys))
        for category in sorted(entries.keys() - fields):
            title = category.replace("_", " ").title()
            f.write(
                f"\n{title}\n{'-' * len(title)}\n\n"
                f".. autosummary::\n    :nosignatures:\n\n    {entries[category]}\n\n"
                f".. toctree::\n    :hidden:\n\n    {entries[category]}\n"
            )

    with open(HOME + "/template/decorators.rst", encoding="utf-8") as template_file:
        template = template_file.read()

    with pages.open(PYROGRAM_API_DEST + "/decorators.rst") as page:
        page.write(
            template.format(
                decorators_hlist="\n    ".join(f"- :meth:`~Client.{name}`" for name in decorators),
                decorators_details="\n".join(
                    f".. autodecorator:: pyrogram.Client.{name}()" for name in decorators
                ),
            )
        )

    handlers = sorted(
        name
        for name in pyrogram.handlers.__all__
        if getattr(pyrogram.handlers, name) is not pyrogram.handlers.Handler
    )

    with open(HOME + "/template/handlers.rst", encoding="utf-8") as template_file:
        template = template_file.read()

    with pages.open(PYROGRAM_API_DEST + "/handlers.rst") as page:
        page.write(
            template.format(
                handlers_hlist="\n    ".join(f"- :class:`{name}`" for name in handlers),
                handlers_details="\n".join(f".. autoclass:: {name}()" for name in handlers),
            )
        )

    types = defaultdict(list)
    public_types = {name: getattr(pyrogram.types, name) for name in sorted(pyrogram.types.__all__)}
    for name, cls in public_types.items():
        namespace = cls.__module__.split(".")[2]
        if namespace == "bots_and_keyboards":
            category = "bot_commands" if name.startswith("BotCommand") else "bot_keyboards"
        else:
            category = {
                "user_and_chats": "users_chats",
                "messages_and_media": "messages_media",
                "inline_mode": "inline_mode",
                "authorization": "authorization",
                "input_content": "input_content",
            }.get(namespace, "other")
        types[category].append(name)

    root = PYROGRAM_API_DEST + "/types"

    with open(HOME + "/template/types.rst", encoding="utf-8") as f:
        template = f.read()

    with pages.open(root + "/index.rst") as f:
        fmt_keys = {category: "\n    ".join(names) for category, names in types.items()}
        for name in public_types:
            write_api_page(pages, root, name, name, f".. autoclass:: pyrogram.types.{name}()\n")

        f.write(template.format(**fmt_keys))

    bound_methods = {}
    for name, cls in public_types.items():
        members = [
            member
            for member, method in sorted(vars(cls).items())
            if not member.startswith("_") and inspect.isfunction(method) and method.__doc__
        ]
        if members:
            bound_methods[name] = members

    root = PYROGRAM_API_DEST + "/bound-methods"

    with open(HOME + "/template/bound-methods.rst", encoding="utf-8") as f:
        template = f.read()

    with pages.open(root + "/index.rst") as f:
        sections = []
        # Keep the established section order and column widths for existing types.
        columns = {
            "Message": 3,
            "Chat": 4,
            "User": 2,
            "CallbackQuery": 3,
            "InlineQuery": 2,
            "PreCheckoutQuery": 2,
            "ShippingQuery": 2,
            "ChatJoinRequest": 2,
            "Story": 3,
            "Folder": 2,
            "ActiveSession": 2,
            "Gift": 2,
            "Animation": 2,
        }
        for name in dict.fromkeys([*columns, *bound_methods]):
            if name not in bound_methods:
                continue

            members = bound_methods[name]
            links = "\n    ".join(f"- :meth:`~{name}.{member}`" for member in members)
            entries = "\n    ".join(f"{member} <{name}.{member}>" for member in members)
            sections.append(
                f"{name}\n{'-' * len(name)}\n\n"
                f".. hlist::\n    :columns: {columns.get(name, 2)}\n\n    {links}\n\n"
                f".. toctree::\n    :hidden:\n\n    {entries}\n"
            )

            for member in members:
                target = f"{name}.{member}"
                write_api_page(
                    pages,
                    root,
                    target,
                    f"{target}()",
                    f".. automethod:: pyrogram.types.{target}()",
                )

        f.write(template.format(sections="\n".join(sections)))

    enums = sorted(pyrogram.enums.__all__)

    root = PYROGRAM_API_DEST + "/enums"

    with open(HOME + "/template/enums.rst", encoding="utf-8") as f:
        template = f.read()

    with pages.open(root + "/index.rst") as f:
        entries = "\n    ".join(enums)
        for name in enums:
            write_api_page(
                pages,
                root,
                name,
                name,
                f".. autoclass:: pyrogram.enums.{name}()\n    :members:\n",
            )

        f.write(template.format(enums_hlist=entries, enums_toctree=entries))


def write_api_page(pages, root: str, name: str, title: str, directive: str) -> None:
    with pages.open(f"{root}/{name}.rst") as page:
        page.write(f"{title}\n{'=' * len(title)}\n\n{directive}")


def start():
    pages = GeneratedPages()

    with open(HOME + "/template/page.txt", encoding="utf-8") as f:
        page_template = f.read()

    with open(HOME + "/template/toctree.txt", encoding="utf-8") as f:
        toctree = f.read()

    generate(
        TYPES_PATH,
        base=TYPES_BASE,
        pages=pages,
        page_template=page_template,
        toctree=toctree,
    )
    generate(
        FUNCTIONS_PATH,
        base=FUNCTIONS_BASE,
        pages=pages,
        page_template=page_template,
        toctree=toctree,
    )
    generate(
        BASE_PATH,
        base=BASE_BASE,
        pages=pages,
        page_template=page_template,
        toctree=toctree,
    )
    pyrogram_api(pages)
    pages.save()


if "__main__" == __name__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

    FUNCTIONS_PATH = "../../pyrogram/raw/functions"
    TYPES_PATH = "../../pyrogram/raw/types"
    BASE_PATH = "../../pyrogram/raw/base"
    HOME = "."
    DESTINATION = "../../docs/source/telegram"
    PYROGRAM_API_DEST = "../../docs/source/api"

    start()
