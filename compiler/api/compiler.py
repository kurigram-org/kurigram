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

import json
import re
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Final, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Mapping

# from autoflake import fix_code
# from black import format_str, FileMode

HOME_PATH = Path("compiler/api")
DESTINATION_PATH = Path("pyrogram/raw")
NOTICE_PATH = "NOTICE"

SECTION_RE = re.compile(r"---(\w+)---")
LAYER_RE = re.compile(r"//\sLAYER\s(\d+)")
COMBINATOR_RE = re.compile(r"^([\w.]+)#([0-9a-f]+)\s(?:.*)=\s([\w<>.]+);$", re.MULTILINE)
ARGS_RE = re.compile(r"[^{](\w+):([\w?!.<>#]+)")
FLAGS_RE = re.compile(r"flags(\d?)\.(\d+)\?")
FLAGS_RE_2 = re.compile(r"flags(\d?)\.(\d+)\?([\w<>.]+)")
FLAGS_RE_3 = re.compile(r"flags(\d?):#")
INT_RE = re.compile(r"int(\d+)")

CORE_TYPES = ["int", "long", "int128", "int256", "double", "bytes", "string", "Bool", "true"]

# The TL core return types have no module under `raw.base`: `Bool`, `int` and `long` decode
#  to Python builtins, and `future_salts` is hand-written in `pyrogram/raw/core` because its
#  constructor is parsed manually (see `source/sys_msgs.tl`).
CORE_RETURN_TYPE_HINTS: Final[Mapping[str, str]] = {
    "Bool": "bool",
    "int": "int",
    "long": "int",
    "FutureSalts": "raw.core.FutureSalts",
}

WARNING = """
# # # # # # # # # # # # # # # # # # # # # # # #
#               !!! WARNING !!!               #
#          This is a generated file!          #
# All changes made in this file will be lost! #
# # # # # # # # # # # # # # # # # # # # # # # #
""".strip()

types_to_constructors = {}
types_to_functions = {}
constructors_to_functions = {}
namespaces_to_types = {}
namespaces_to_constructors = {}
namespaces_to_functions = {}


class Combinator(NamedTuple):
    section: str
    qualname: str
    namespace: str
    name: str
    id: str
    has_flags: bool
    args: list[tuple[str, str]]
    qualtype: str
    typespace: str
    type: str


def snake(s: str):
    # https://stackoverflow.com/q/1175208
    s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", s)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()


def camel(s: str):
    return "".join([i[0].upper() + i[1:] for i in s.split("_")])


def vector_element(vector: str) -> str:
    """The `X` of a `Vector<X>`"""
    return vector.split("<")[1][:-1]


def qualified_name(qualtype: str) -> str:
    """`namespace.Name` for a namespaced type, `Name` for a bare one"""
    namespace, name = qualtype.split(".") if "." in qualtype else ("", qualtype)

    return ".".join([namespace, name]).strip(".")


def resolved_return_type(name: str) -> str:
    """`raw.base.<Type>` for a schema type, the real Python type for a TL core one"""
    return CORE_RETURN_TYPE_HINTS.get(name, f"raw.base.{qualified_name(name)}")


# noinspection PyShadowingBuiltins, PyShadowingNames
def get_return_type_hint(qualtype: str) -> str:
    """Get return type hint for generic TLObject"""
    # `X` is the schema's own type variable, declared `{X:Type}` and bound by the `!X` argument:
    #  the function returns whatever the query it wraps returns. `ReturnType` names a real object
    #  the generated module imports, so unlike the branches below it is not quoted.
    if qualtype == "X":
        return "ReturnType"

    if qualtype.startswith("Vector"):
        hint = f"list[{resolved_return_type(vector_element(qualtype))}]"
    else:
        hint = resolved_return_type(qualtype)

    # This goes in `class X(TLObject[...])`, a base-class subscript, not an annotation, so
    #  the future import does not defer it: unquoted, `raw` is `TYPE_CHECKING`-only and it
    #  raises `NameError: name 'raw' is not defined` at import time.
    return f'"{hint}"'


# noinspection PyShadowingBuiltins, PyShadowingNames
def get_type_hint(type: str) -> str:
    is_flag = FLAGS_RE.match(type)
    is_core = False

    if is_flag:
        type = type.split("?")[1]

    if type in CORE_TYPES:
        is_core = True

        if type == "long" or "int" in type:
            type = "int"
        elif type == "double":
            type = "float"
        elif type == "string":
            type = "str"
        elif type in ["Bool", "true"]:
            type = "bool"
        else:  # bytes and object
            type = "bytes"

    if type == "Object":
        return "TLObject"

    # The query a schema-generic function wraps. Carrying the variable here is what binds it,
    #  so `InvokeWithoutUpdates(query=GetHistory(...))` is a `TLObject` of the query's own type.
    if type == "!X":
        return "TLObject[ReturnType]"

    if re.match("^vector", type, re.I):
        is_core = True

        element = get_type_hint(vector_element(type))
        type = f"list[{element}]"

    if is_core:
        return f"{type} | None = None" if is_flag else type

    qualname = f"raw.base.{qualified_name(type)}"

    return f"{qualname} | None = None" if is_flag else qualname


def sort_args(args):
    """Put flags at the end"""
    args = args.copy()
    flags = [i for i in args if FLAGS_RE.match(i[1])]

    for i in flags:
        args.remove(i)

    for i in args[:]:
        if re.match(r"flags\d?", i[0]) and i[1] == "#":
            args.remove(i)

    return args + flags


def remove_whitespaces(source: str) -> str:
    """Remove whitespaces from blank lines"""
    lines = source.split("\n")

    for i, _ in enumerate(lines):
        if re.match(r"^\s+$", lines[i]):
            lines[i] = ""

    return "\n".join(lines)


def get_docstring_arg_type(t: str):
    if t in CORE_TYPES:
        if t == "long":
            return "``int`` ``64-bit``"
        elif "int" in t:
            size = INT_RE.match(t)
            return f"``int`` ``{size.group(1)}-bit``" if size else "``int`` ``32-bit``"
        elif t == "double":
            return "``float`` ``64-bit``"
        elif t == "string":
            return "``str``"
        elif t == "true":
            return "``bool``"
        else:
            return f"``{t.lower()}``"
    elif t == "TLObject" or t == "X":
        return "Any object from :obj:`~pyrogram.raw.types`"
    elif t == "!X":
        return "Any function from :obj:`~pyrogram.raw.functions`"
    elif t.lower().startswith("vector"):
        return "List of " + get_docstring_arg_type(t.split("<", 1)[1][:-1])
    else:
        return f":obj:`{t} <pyrogram.raw.base.{t}>`"


def get_references(t: str, kind: str):
    if kind == "constructors":
        t = constructors_to_functions.get(t)
    elif kind == "types":
        t = types_to_functions.get(t)
    else:
        raise ValueError("Invalid kind")

    if t:
        return "\n            ".join(t), len(t)

    return None, 0


def indent_desc(desc: str, indent: str = "    ") -> str:
    lines = desc.splitlines()

    if len(lines) <= 1:
        return desc

    first, *rest = lines

    return first + "\n" + "\n".join((indent + line if line.strip() else "") for line in rest)


# noinspection PyShadowingBuiltins
def start(format: bool = False):
    try:
        with (HOME_PATH / "docs.json").open(encoding="utf-8") as f:
            docs = json.load(f)
    except FileNotFoundError:
        docs = {"type": {}, "constructor": {}, "method": {}}

    shutil.rmtree(DESTINATION_PATH / "types", ignore_errors=True)
    shutil.rmtree(DESTINATION_PATH / "functions", ignore_errors=True)
    shutil.rmtree(DESTINATION_PATH / "base", ignore_errors=True)

    with (
        open(HOME_PATH / "source/auth_key.tl", encoding="utf-8") as f1,
        open(HOME_PATH / "source/sys_msgs.tl", encoding="utf-8") as f2,
        open(HOME_PATH / "source/main_api.tl", encoding="utf-8") as f3,
    ):
        schema = (f1.read() + f2.read() + f3.read()).splitlines()

    with (
        open(HOME_PATH / "template/type.txt", encoding="utf-8") as f1,
        open(HOME_PATH / "template/combinator.txt", encoding="utf-8") as f2,
    ):
        type_tmpl = f1.read()
        combinator_tmpl = f2.read()

    with open(NOTICE_PATH, encoding="utf-8") as f:
        notice = []

        for line in f.readlines():
            notice.append(f"#  {line}".strip())

        notice = "\n".join(notice)

    section = None
    layer = None
    combinators = []

    for line in schema:
        # Check for section changer lines
        section_match = SECTION_RE.match(line)
        if section_match:
            section = section_match.group(1)
            continue

        # Save the layer version
        layer_match = LAYER_RE.match(line)
        if layer_match:
            layer = layer_match.group(1)
            continue

        combinator_match = COMBINATOR_RE.match(line)
        if combinator_match:
            # noinspection PyShadowingBuiltins
            qualname, id, qualtype = combinator_match.groups()

            namespace, name = qualname.split(".") if "." in qualname else ("", qualname)
            name = camel(name)
            qualname = ".".join([namespace, name]).lstrip(".")

            typespace, type = qualtype.split(".") if "." in qualtype else ("", qualtype)
            type = camel(type)
            qualtype = ".".join([typespace, type]).lstrip(".")

            # Pingu!
            has_flags = not not FLAGS_RE_3.findall(line)

            args = ARGS_RE.findall(line)

            # Fix arg name being reserved python keyword
            for i, item in enumerate(args):
                if item[0] == "self":
                    args[i] = ("is_self", item[1])

                if item[0] == "from":
                    args[i] = ("from_peer", item[1])

            combinator = Combinator(
                section=section,
                qualname=qualname,
                namespace=namespace,
                name=name,
                id=f"0x{id}",
                has_flags=has_flags,
                args=args,
                qualtype=qualtype,
                typespace=typespace,
                type=type,
            )

            combinators.append(combinator)

    for c in combinators:
        qualtype = c.qualtype

        if qualtype.startswith("Vector"):
            qualtype = qualtype.split("<")[1][:-1]

        d = types_to_constructors if c.section == "types" else types_to_functions

        if qualtype not in d:
            d[qualtype] = []

        d[qualtype].append(c.qualname)

        if c.section == "types":
            key = c.namespace

            if key not in namespaces_to_types:
                namespaces_to_types[key] = []

            if c.type not in namespaces_to_types[key]:
                namespaces_to_types[key].append(c.type)

    for k, v in types_to_constructors.items():
        for i in v:
            try:
                constructors_to_functions[i] = types_to_functions[k]
            except KeyError:
                pass

    # import json
    # print(json.dumps(namespaces_to_types, indent=2))

    for qualtype, qualtype_constructors in types_to_constructors.items():
        typespace, type = qualtype.split(".") if "." in qualtype else ("", qualtype)
        dir_path = DESTINATION_PATH / "base" / typespace

        module = type

        if module == "Updates":
            module = "UpdatesT"

        dir_path.mkdir(parents=True, exist_ok=True)

        constructors = sorted(qualtype_constructors)
        constr_count = len(constructors)
        items = "\n            ".join([f"{c}" for c in constructors])

        type_docs = docs["type"].get(qualtype, None)

        if type_docs:
            type_docs = type_docs["desc"]
        else:
            type_docs = "Telegram API base type."

        docstring = indent_desc(type_docs)

        docstring += (
            f"\n\n    Constructors:\n"
            f"        This base type has {constr_count} constructor{'s' if constr_count > 1 else ''} available.\n\n"
            f"        .. currentmodule:: pyrogram.raw.types\n\n"
            f"        .. autosummary::\n"
            f"            :nosignatures:\n\n"
            f"            {items}"
        )

        references, ref_count = get_references(qualtype, "types")

        if references:
            docstring += (
                f"\n\n    Functions:\n        This object can be returned by "
                f"{ref_count} function{'s' if ref_count > 1 else ''}.\n\n"
                f"        .. currentmodule:: pyrogram.raw.functions\n\n"
                f"        .. autosummary::\n"
                f"            :nosignatures:\n\n"
                f"            " + references
            )

        with open(dir_path / f"{snake(module)}.py", "w", encoding="utf-8") as f:
            f.write(
                type_tmpl.format(
                    notice=notice,
                    warning=WARNING,
                    docstring=docstring,
                    name=type,
                    qualname=qualtype,
                    types=" | ".join([f"raw.types.{c}" for c in constructors]),
                    doc_name=snake(type).replace("_", "-"),
                )
            )

    for c in combinators:
        sorted_args = sort_args(c.args)

        arguments = (", *, " if c.args else "") + (
            ", ".join([f"{i[0]}: {get_type_hint(i[1])}" for i in sorted_args])
            if sorted_args
            else ""
        )

        fields = (
            "\n        ".join([f"self.{i[0]} = {i[0]}  # {i[1]}" for i in sorted_args])
            if sorted_args
            else "pass"
        )

        docstring = ""
        docstring_args = []

        if c.section == "functions":
            combinator_doc = docs["method"].get(c.qualname, {})
        else:
            combinator_doc = docs["constructor"].get(c.qualname, {})

        for arg in sorted_args:
            arg_name, arg_type = arg
            is_optional = FLAGS_RE.match(arg_type)
            arg_type = arg_type.split("?")[-1]

            arg_docs = indent_desc(
                combinator_doc.get("params", {}).get(arg_name, "N/A"), indent="            "
            )

            docstring_args.append(
                "{} ({}{}):\n            {}\n".format(
                    arg_name,
                    get_docstring_arg_type(arg_type),
                    ", *optional*" if is_optional else "",
                    arg_docs,
                )
            )

        if c.section == "types":
            constructor_docs = combinator_doc.get("desc", "Telegram API type.")
            docstring += indent_desc(constructor_docs) + "\n"
            docstring += f"\n    Constructor of :obj:`~pyrogram.raw.base.{c.qualtype}`."
        else:
            function_docs = combinator_doc

            if function_docs:
                docstring += indent_desc(function_docs.get("desc", "").strip()) + "\n"

                if function_docs.get("usable_by"):
                    docstring += (
                        "\n    .. include:: /_includes/usable-by/"
                        + function_docs["usable_by"]
                        + ".rst"
                    )

                if function_docs.get("can_use_without_auth"):
                    docstring += (
                        "\n\n    .. note::\n\n        "
                        "This method can be used by not yet logged in connections."
                    )

                if function_docs.get("can_use_business_connection"):
                    docstring += (
                        "\n\n    .. note::\n\n        "
                        "This method can be invoked over a `business connection » <https://corefork.telegram.org/api/bots/connected-business-bots>`__"
                    )
            else:
                docstring += "Telegram API function."

        docstring += f"\n\n    Details:\n        - Layer: ``{layer}``\n        - ID: ``{c.id[2:].upper()}``\n\n"
        docstring += "    Parameters:\n        " + (
            "\n        ".join(docstring_args) if docstring_args else "No parameters required.\n"
        )

        if c.section == "functions":
            if errors := combinator_doc.get("errors"):
                docstring += "\n    Raises:\n"
                for error in errors:
                    description = (
                        error["description"].replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
                    )
                    docstring += (
                        f"        :obj:`~pyrogram.errors.{error['exception']}`: {description}\n"
                    )

            docstring += "\n    Returns:\n        " + get_docstring_arg_type(c.qualtype)
        else:
            references, count = get_references(c.qualname, "constructors")

            if references:
                docstring += (
                    f"\n    Functions:\n        This object can be returned by "
                    f"{count} function{'s' if count > 1 else ''}.\n\n"
                    f"        .. currentmodule:: pyrogram.raw.functions\n\n"
                    f"        .. autosummary::\n"
                    f"            :nosignatures:\n\n"
                    f"            " + references
                )

        write_types = read_types = "" if c.has_flags else "# No flags\n        "

        for arg_name, arg_type in c.args:
            flag = FLAGS_RE_2.match(arg_type)

            if re.match(r"flags\d?", arg_name) and arg_type == "#":
                write_flags = []
                flag_fields: dict[str, list[tuple[str, str]]] = {}

                for i in c.args:
                    flag = FLAGS_RE_2.match(i[1])

                    if flag:
                        if arg_name != f"flags{flag.group(1)}":
                            continue

                        flag_fields.setdefault(flag.group(2), []).append((i[0], flag.group(3)))

                        if flag.group(3) == "true":
                            write_flags.append(
                                f"{arg_name} |= (1 << {flag.group(2)}) if self.{i[0]} else 0"
                            )
                        else:
                            write_flags.append(
                                f"{arg_name} |= (1 << {flag.group(2)}) if self.{i[0]} is not None else 0"
                            )

                for bit, members in flag_fields.items():
                    if len(members) < 2:
                        continue

                    # Flag-only fields have no payload. Setting the bit requires every payload field.
                    payload_fields = [name for name, field_type in members if field_type != "true"]
                    if not payload_fields:
                        continue

                    missing = " or ".join(f"self.{name} is None" for name in payload_fields)
                    required = ", ".join(payload_fields)
                    write_flags.extend(
                        [
                            f"if {arg_name} & (1 << {bit}) and ({missing}):",
                            f'    raise ValueError("{c.name} requires all of: {required}")',
                        ]
                    )

                write_flags = "\n        ".join(
                    [
                        f"{arg_name} = 0",
                        "\n        ".join(write_flags),
                        f"b.write(Int({arg_name}))\n        ",
                    ]
                )

                write_types += write_flags
                read_types += f"\n        {arg_name} = Int.read(b)\n        "

                continue

            if flag:
                number, index, flag_type = flag.groups()

                # Write under the bit already computed, never a second test on the field: the
                #  two drifted apart once each way (an empty lone vector written with its bit
                #  clear, a quiz's `solution_entities` skipped with its bit set by `solution`).
                #  https://github.com/kurigram-org/kurigram/issues/351
                write_if_flag_set = f"if flags{number} & (1 << {index}):\n            "

                if flag_type == "true":
                    read_types += "\n        "
                    read_types += f"{arg_name} = True if flags{number} & (1 << {index}) else False"
                elif flag_type in CORE_TYPES:
                    write_types += "\n        "
                    write_types += write_if_flag_set
                    write_types += f"b.write({flag_type.title()}(self.{arg_name}))\n        "

                    read_types += "\n        "
                    read_types += f"{arg_name} = {flag_type.title()}.read(b) if flags{number} & (1 << {index}) else None"
                elif "vector" in flag_type.lower():
                    sub_type = arg_type.split("<")[1][:-1]

                    write_types += "\n        "
                    write_types += write_if_flag_set

                    # A sibling may set the shared bit while this vector is `None`, as
                    #  `inputMediaPoll` does with `solution` and `solution_entities`.
                    write_types += "b.write(Vector(self.{} or []{}))\n        ".format(
                        arg_name, f", {sub_type.title()}" if sub_type in CORE_TYPES else ""
                    )

                    read_types += "\n        "
                    read_types += (
                        "{} = TLObject.read(b{}) if flags{} & (1 << {}) else None\n        ".format(
                            arg_name,
                            f", {sub_type.title()}" if sub_type in CORE_TYPES else ", TLObject",
                            number,
                            index,
                        )
                    )
                else:
                    write_types += "\n        "
                    write_types += write_if_flag_set
                    write_types += f"b.write(self.{arg_name}.write())\n        "

                    read_types += "\n        "
                    read_types += f"{arg_name} = TLObject.read(b) if flags{number} & (1 << {index}) else None\n        "
            else:
                if arg_type in CORE_TYPES:
                    write_types += "\n        "
                    write_types += f"b.write({arg_type.title()}(self.{arg_name}))\n        "

                    read_types += "\n        "
                    read_types += f"{arg_name} = {arg_type.title()}.read(b)\n        "
                elif "vector" in arg_type.lower():
                    sub_type = arg_type.split("<")[1][:-1]

                    write_types += "\n        "
                    write_types += "b.write(Vector(self.{}{}))\n        ".format(
                        arg_name, f", {sub_type.title()}" if sub_type in CORE_TYPES else ""
                    )

                    read_types += "\n        "
                    read_types += "{} = TLObject.read(b{})\n        ".format(
                        arg_name,
                        f", {sub_type.title()}" if sub_type in CORE_TYPES else ", TLObject",
                    )
                else:
                    write_types += "\n        "
                    write_types += f"b.write(self.{arg_name}.write())\n        "

                    read_types += "\n        "
                    read_types += f"{arg_name} = TLObject.read(b)\n        "

        slots = ", ".join([f'"{i[0]}"' for i in sorted_args])
        return_arguments = ", ".join([f"{i[0]}={i[0]}" for i in sorted_args])

        # Generate generic type hint for functions
        if c.section == "functions":
            generic_type = f"[{get_return_type_hint(c.qualtype)}]"
        else:
            generic_type = ""

        # Only a schema-generic function writes `ReturnType`, so only its module imports it.
        return_type_import = ", ReturnType" if c.qualtype == "X" else ""

        compiled_combinator = combinator_tmpl.format(
            notice=notice,
            warning=WARNING,
            name=c.name,
            docstring=docstring,
            slots=slots,
            id=c.id,
            qualname=f"{c.section}.{c.qualname}",
            arguments=arguments,
            fields=fields,
            read_types=read_types,
            write_types=write_types,
            return_arguments=return_arguments,
            generic_type=generic_type,
            return_type_import=return_type_import,
        )

        directory = "types" if c.section == "types" else c.section

        dir_path = DESTINATION_PATH / directory / c.namespace

        dir_path.mkdir(parents=True, exist_ok=True)

        module = c.name

        if module == "Updates":
            module = "UpdatesT"

        with open(dir_path / f"{snake(module)}.py", "w", encoding="utf-8") as f:
            f.write(compiled_combinator)

        d = namespaces_to_constructors if c.section == "types" else namespaces_to_functions

        if c.namespace not in d:
            d[c.namespace] = []

        d[c.namespace].append(c.name)

    for namespace, types in namespaces_to_types.items():
        with open(
            DESTINATION_PATH / "base" / namespace / "__init__.py", "w", encoding="utf-8"
        ) as f:
            f.write(f"{notice}\n\n")
            f.write(f"{WARNING}\n\n")

            for t in types:
                module = t

                if module == "Updates":
                    module = "UpdatesT"

                f.write(f"from .{snake(module)} import {t}\n")

            if not namespace:
                f.write(f"from . import {', '.join(filter(bool, namespaces_to_types))}")

    for namespace, types in namespaces_to_constructors.items():
        with open(
            DESTINATION_PATH / "types" / namespace / "__init__.py", "w", encoding="utf-8"
        ) as f:
            f.write(f"{notice}\n\n")
            f.write(f"{WARNING}\n\n")

            for t in types:
                module = t

                if module == "Updates":
                    module = "UpdatesT"

                f.write(f"from .{snake(module)} import {t}\n")

            if not namespace:
                f.write(f"from . import {', '.join(filter(bool, namespaces_to_constructors))}\n")

    for namespace, types in namespaces_to_functions.items():
        with open(
            DESTINATION_PATH / "functions" / namespace / "__init__.py", "w", encoding="utf-8"
        ) as f:
            f.write(f"{notice}\n\n")
            f.write(f"{WARNING}\n\n")

            for t in types:
                module = t

                if module == "Updates":
                    module = "UpdatesT"

                f.write(f"from .{snake(module)} import {t}\n")

            if not namespace:
                f.write(f"from . import {', '.join(filter(bool, namespaces_to_functions))}")

    with open(DESTINATION_PATH / "all.py", "w", encoding="utf-8") as f:
        f.write(notice + "\n\n")
        f.write(WARNING + "\n\n")
        f.write(f"layer = {layer}\n\n")
        f.write("objects = {")

        for c in combinators:
            f.write(f'\n    {c.id}: "pyrogram.raw.{c.section}.{c.qualname}",')

        f.write('\n    0xbc799737: "pyrogram.raw.core.BoolFalse",')
        f.write('\n    0x997275b5: "pyrogram.raw.core.BoolTrue",')
        f.write('\n    0x1cb5c415: "pyrogram.raw.core.Vector",')
        f.write('\n    0x73f1f8dc: "pyrogram.raw.core.MsgContainer",')
        f.write('\n    0xae500895: "pyrogram.raw.core.FutureSalts",')
        f.write('\n    0x0949d9dc: "pyrogram.raw.core.FutureSalt",')
        f.write('\n    0x3072cfa1: "pyrogram.raw.core.GzipPacked",')
        f.write('\n    0x5bb8e511: "pyrogram.raw.core.Message",')

        f.write("\n}\n")


if "__main__" == __name__:
    HOME_PATH = Path()
    DESTINATION_PATH = Path("../../pyrogram/raw")
    NOTICE_PATH = Path("../../NOTICE")

    start(format=False)
