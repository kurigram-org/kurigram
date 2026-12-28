"""Serialize rich message trees using Telegram's rich formatting dialects.

HTML fallbacks deliberately render their children as HTML too: Markdown is not
parsed inside most block HTML elements by Telegram.
"""

from __future__ import annotations as _annotations

import re
import warnings
from contextlib import contextmanager
from enum import Enum
from html import escape
from typing import TYPE_CHECKING, Final, TypeAlias

from pyrogram import enums, types, utils
from pyrogram.types.messages_and_media.rich_text import UnsupportedRichContentWarning

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sequence

_AttributeValue: TypeAlias = str | int | float | bool | None

_MARKDOWN_PUNCTUATION: Final[re.Pattern[str]] = re.compile(r"([\\`*_{}\[\]()#+.!|~=$^-])")
_BULLET_LABELS: Final[tuple[str, ...]] = ("•", "-", "*", "+")
_MARKDOWN_ALIGNMENT: Final[dict[str, str]] = {
    "left": ":---",
    "center": ":---:",
    "right": "---:",
}


class _Syntax(Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    # HTML inside Markdown: a reader may parse Markdown punctuation in it, so literals need
    #  entities. CommonMark does inside `tg-*` tags, which are no HTML block names to it.
    INLINE_HTML = "inline_html"


class _ButtonAction(Enum):
    # Each value names both the `RichMessageButton` field and the `type` of `<tg-button>`.
    URL = "url"
    CALLBACK_DATA = "callback_data"
    WEB_APP = "web_app"
    LOGIN_URL = "login_url"
    INLINE_QUERY = "switch_inline_query"
    INLINE_QUERY_HERE = "switch_inline_query_current_chat"
    INLINE_QUERY_IN_CHOSEN_CHAT = "switch_inline_query_chosen_chat"
    COPY_TEXT = "copy_text"
    DISABLED = "disabled"


def _as_html(syntax: _Syntax) -> _Syntax:
    return _Syntax.INLINE_HTML if syntax is _Syntax.MARKDOWN else syntax


def _tag(
    name: str,
    *,
    content: str | None = None,
    attributes: Mapping[str, _AttributeValue] | None = None,
) -> str:
    rendered = "".join(
        f" {key}" if value is True else f' {key}="{_attribute(value)}"'
        for key, value in (attributes or {}).items()
        if value is not None and value is not False
    )

    if content is None:
        return f"<{name}{rendered}/>"

    return f"<{name}{rendered}>{content}</{name}>"


def _attribute(value: _AttributeValue) -> str:
    # A raw line ending in a tag would end a Markdown heading, and a blank line any block.
    return _line_endings(escape(str(value), quote=True), newline="&#10;")


def _line_endings(
    text: str,
    *,
    newline: str,
) -> str:
    # CommonMark ends a line at `\r` too, so a bare one is kept as an entity.
    return text.replace("\r", "&#13;").replace("\n", newline)


def _entities(text: str) -> str:
    # Numeric entities protect literals when Telegram parses Markdown
    #  inside inline HTML. Backslashes would be visible in HTML mode.
    return _MARKDOWN_PUNCTUATION.sub(lambda match: f"&#{ord(match[0])};", text)


def _literal(
    text: str,
    *,
    syntax: _Syntax,
) -> str:
    text = escape(text, quote=False)

    if syntax is _Syntax.INLINE_HTML:
        text = _entities(text)

    if syntax is _Syntax.MARKDOWN:
        # Escape punctuation even at line starts, where it may introduce a block.
        text = _MARKDOWN_PUNCTUATION.sub(r"\\\1", text)

    return _line_endings(text, newline="<br>")


def _verbatim(
    text: str,
    *,
    syntax: _Syntax,
) -> str:
    # Code and formulas keep their newlines and backslashes as written. Inside
    #  Markdown a newline is an entity: a raw one ends a heading or list item,
    #  and a blank line ends any block, HTML blocks such as `<p>` included.
    text = escape(text, quote=False)

    if syntax is _Syntax.HTML:
        return text

    return _line_endings(_entities(text), newline="&#10;")


def _longest_backtick_run(text: str) -> int:
    return max((len(run) for run in re.findall(r"`+", text)), default=0)


def _is_bullet(item: types.RichBlockListItem) -> bool:
    return item.value is None and item.type is None and item.label in _BULLET_LABELS


class RichMessageSerializer:
    """Serialize a tree, naming each media file by an alias collected in ``media``."""

    def __init__(self) -> None:
        self._media: dict[str, types.InputRichMessageMedia] = {}
        self._held_warnings: list[str] | None = None

    @property
    def media(self) -> list[types.InputRichMessageMedia]:
        """The files behind the ``tg://`` media links of the rendered text, in alias order."""
        return list(self._media.values())

    def _warn(
        self,
        node: types.Object,
        *,
        path: str,
        reason: str = "skipping unsupported content or formatting",
    ) -> None:
        name: str = getattr(node, "original_type", None) or type(node).__name__
        self._report(f"Unsupported rich content {name} at {path}; {reason}; content={node!r}")

    def _report(self, message: str) -> None:
        if self._held_warnings is not None:
            self._held_warnings.append(message)
            return

        warnings.warn(
            message,
            UnsupportedRichContentWarning,
            stacklevel=5,
        )

    @contextmanager
    def _holding_warnings(self) -> Generator[list[str]]:
        """Hold back the warnings of a Markdown attempt that may be discarded for its HTML form."""
        outer = self._held_warnings
        held: list[str] = []
        self._held_warnings = held

        try:
            yield held
        finally:
            self._held_warnings = outer

    def _release(self, held: list[str]) -> None:
        for message in held:
            self._report(message)

    def render(
        self,
        message: types.RichMessage,
        *,
        html: bool,
    ) -> str:
        return self.blocks(
            message.blocks,
            syntax=_Syntax.HTML if html else _Syntax.MARKDOWN,
            path="blocks",
        )

    def blocks(
        self,
        blocks: Sequence[types.RichBlock],
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        if syntax is not _Syntax.MARKDOWN:
            rendered = (
                self.block(
                    block,
                    syntax=syntax,
                    path=f"{path}[{index}]",
                )
                for index, block in enumerate(blocks)
            )

            return "\n".join(part for part in rendered if part)

        parts: list[str] = []
        follows_list: bool = False

        for index, block in enumerate(blocks):
            is_list: bool = type(block) is types.RichBlockList
            # CommonMark joins two Markdown lists separated only by a blank line into one.
            part = self.block(
                block,
                syntax=_Syntax.INLINE_HTML if is_list and follows_list else syntax,
                path=f"{path}[{index}]",
            )

            if part:
                parts.append(part)
                follows_list = is_list

        return "\n\n".join(parts)

    def plain_text(
        self,
        node: types.RichText | None,
        *,
        path: str,
    ) -> str:
        # Validate and warn through the same dispatcher before dropping formatting:
        #  code blocks still report unknown wrappers inside their text.
        self.text(
            node,
            syntax=_Syntax.HTML,
            path=path,
        )

        return types.RichText._to_plain_text(node)

    def text(
        self,
        node: types.RichText | None,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        if node is None:
            return ""

        if isinstance(node, str):
            return _literal(node, syntax=syntax)

        if isinstance(node, (list, tuple)):
            return "".join(
                self.text(
                    value,
                    syntax=self._sequence_item_syntax(
                        node,
                        index=index,
                        syntax=syntax,
                    ),
                    path=f"{path}[{index}]",
                )
                for index, value in enumerate(node)
            )

        return self._formatted_text(
            node,
            syntax=syntax,
            path=path,
        )

    @staticmethod
    def _sequence_item_syntax(
        node: Sequence[types.RichText],
        *,
        index: int,
        syntax: _Syntax,
    ) -> _Syntax:
        if syntax is not _Syntax.MARKDOWN or isinstance(node[index], str):
            return syntax

        before = types.RichText._to_plain_text(node[index - 1]) if index else ""
        after = types.RichText._to_plain_text(node[index + 1]) if index + 1 < len(node) else ""

        # Markdown delimiters cannot open or close in the middle of a word.
        if (before and not before[-1].isspace()) or (after and not after[0].isspace()):
            return _Syntax.INLINE_HTML

        return syntax

    def _formatted_text(
        self,
        node: types.RichText,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        kind = type(node)
        inline_syntax = _as_html(syntax)
        text_path = f"{path}.text"
        styles = {
            types.RichTextBold: ("b", "**"),
            types.RichTextItalic: ("i", "*"),
            types.RichTextUnderline: ("u", None),
            types.RichTextStrikethrough: ("s", "~~"),
            types.RichTextSpoiler: ("tg-spoiler", "||"),
            types.RichTextMarked: ("mark", "=="),
            types.RichTextSubscript: ("sub", None),
            types.RichTextSuperscript: ("sup", None),
        }

        if kind in styles:
            tag, delimiter = styles[kind]

            return self._styled(
                node,
                tag=tag,
                delimiter=delimiter,
                syntax=syntax,
                path=text_path,
            )

        if kind is types.RichTextCode:
            return self._code(
                self.plain_text(node.text, path=text_path),
                syntax=syntax,
            )

        if kind is types.RichTextMathematicalExpression:
            return _tag(
                "tg-math",
                content=_verbatim(node.expression, syntax=syntax),
            )

        if kind is types.RichTextCustomEmoji:
            return _tag(
                "tg-emoji",
                content=_literal(node.alternative_text, syntax=inline_syntax),
                attributes={"emoji-id": node.custom_emoji_id},
            )

        if kind is types.RichTextDateTime:
            return _tag(
                "tg-time",
                content=self.text(
                    node.text,
                    syntax=inline_syntax,
                    path=text_path,
                ),
                attributes={
                    "unix": utils.datetime_to_timestamp(node.date),
                    "format": node.date_time_format,
                },
            )

        if kind is types.RichTextButton:
            return self.button(
                node.button,
                syntax=inline_syntax,
                path=f"{path}.button",
            )

        if kind is types.RichTextAnchor:
            anchor = _tag(
                "a",
                content="",
                attributes={"name": node.name},
            )

            return anchor + self.text(
                node.text,
                syntax=syntax,
                path=text_path,
            )

        if kind is types.RichTextReference:
            return _tag(
                "tg-reference",
                content=self.text(
                    node.text,
                    syntax=inline_syntax,
                    path=text_path,
                ),
                attributes={"name": node.name},
            )

        # The parser leaves `user` empty when the update did not carry the mentioned user.
        if kind is types.RichTextTextMention and node.user is None:
            self._warn(
                node,
                path=path,
                reason="the mentioned user is unknown; retaining its text",
            )

            return self.text(
                node.text,
                syntax=syntax,
                path=text_path,
            )

        url = self._link_url(node)

        if url is not None:
            # HTML avoids ambiguous parentheses and quotes in Markdown links.
            return _tag(
                "a",
                content=self.text(
                    node.text,
                    syntax=inline_syntax,
                    path=text_path,
                ),
                attributes={"href": url},
            )

        if kind in (
            types.RichTextMention,
            types.RichTextHashtag,
            types.RichTextCashtag,
            types.RichTextBotCommand,
            types.RichTextBankCardNumber,
            types.RichTextTonAddress,
        ):
            return self.text(
                node.text,
                syntax=syntax,
                path=text_path,
            )

        self._warn(node, path=path)

        return self.text(
            getattr(node, "text", None),
            syntax=syntax,
            path=text_path,
        )

    @staticmethod
    def _link_url(node: types.RichText) -> str | None:
        kind = type(node)

        if kind is types.RichTextTextMention:
            return f"tg://user?id={node.user.id}"

        links = {
            types.RichTextUrl: ("url", ""),
            types.RichTextEmailAddress: ("email_address", "mailto:"),
            types.RichTextPhoneNumber: ("phone_number", "tel:"),
            types.RichTextAnchorLink: ("anchor_name", "#"),
            types.RichTextReferenceLink: ("reference_name", "#"),
        }

        if kind not in links:
            return None

        field, prefix = links[kind]

        return prefix + getattr(node, field)

    def _styled(
        self,
        node: types.RichText,
        *,
        tag: str,
        delimiter: str | None,
        syntax: _Syntax,
        path: str,
    ) -> str:
        inline_syntax = _as_html(syntax)

        if syntax is not _Syntax.MARKDOWN or delimiter is None:
            content = self.text(
                node.text,
                syntax=inline_syntax,
                path=path,
            )

            return _tag(tag, content=content)

        with self._holding_warnings() as held:
            content = self.text(
                node.text,
                syntax=syntax,
                path=path,
            )

        # Delimiters cannot open or close next to whitespace. Use HTML when
        #  nesting the same delimiter would make the syntax ambiguous.
        if not content or content != content.strip() or delimiter in content:
            return _tag(
                tag,
                content=self.text(
                    node.text,
                    syntax=inline_syntax,
                    path=path,
                ),
            )

        self._release(held)

        return delimiter + content + delimiter

    @staticmethod
    def _code(
        content: str,
        *,
        syntax: _Syntax,
    ) -> str:
        if (
            syntax is not _Syntax.MARKDOWN
            or not content.strip()
            or any(character in content for character in "\r\n")
        ):
            return _tag(
                "code",
                content=_verbatim(content, syntax=syntax),
            )

        fence: str = "`" * (_longest_backtick_run(content) + 1)
        padding = " " if content.startswith(("`", " ")) or content.endswith(("`", " ")) else ""

        return fence + padding + content + padding + fence

    def button(
        self,
        node: types.RichMessageButton,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        content = self.text(
            node.text,
            syntax=syntax,
            path=f"{path}.text",
        )

        selected = [action for action in _ButtonAction if getattr(node, action.value) is not None]

        if len(selected) != 1:
            self._warn(
                node,
                path=path,
                reason="expected exactly one button action; retaining its text",
            )

            return content

        attributes = self._button_attributes(
            node,
            action=selected[0],
            path=path,
        )

        if attributes is None:
            return content

        return _tag(
            "tg-button",
            content=content,
            attributes=attributes,
        )

    def _button_attributes(
        self,
        node: types.RichMessageButton,
        *,
        action: _ButtonAction,
        path: str,
    ) -> dict[str, _AttributeValue] | None:
        value = getattr(node, action.value)
        attributes: dict[str, _AttributeValue] = {"type": action.value}

        if node.style not in (None, enums.ButtonStyle.DEFAULT):
            attributes["style"] = node.style.value

        if action is _ButtonAction.CALLBACK_DATA and isinstance(value, bytes):
            try:
                value = value.decode("utf-8")
            except UnicodeDecodeError:
                self._warn(
                    node,
                    path=path,
                    reason="callback data is not UTF-8 and cannot be represented in HTML/Markdown; "
                    "use blocks to preserve binary data; retaining its text",
                )

                return None

        if action is _ButtonAction.LOGIN_URL and value.bot_username:
            self._warn(
                node,
                path=path,
                reason="HTML/Markdown login buttons use the sending bot; "
                "use blocks to preserve bot_username; retaining its text",
            )

            return None

        if action is _ButtonAction.CALLBACK_DATA:
            attributes["data"] = value

        if action in (_ButtonAction.URL, _ButtonAction.WEB_APP, _ButtonAction.LOGIN_URL):
            attributes["url"] = value if action is _ButtonAction.URL else value.url

        if action is _ButtonAction.LOGIN_URL:
            attributes["forward-text"] = value.forward_text
            attributes["request-write-access"] = value.request_write_access

        if action in (
            _ButtonAction.INLINE_QUERY,
            _ButtonAction.INLINE_QUERY_HERE,
        ):
            attributes["query"] = value

        if action is _ButtonAction.INLINE_QUERY_IN_CHOSEN_CHAT:
            attributes["query"] = value.query or ""
            attributes["allow-user-chats"] = value.allow_user_chats
            attributes["allow-bot-chats"] = value.allow_bot_chats
            attributes["allow-group-chats"] = value.allow_group_chats
            attributes["allow-channel-chats"] = value.allow_channel_chats

        if action is _ButtonAction.COPY_TEXT:
            attributes["text"] = value.text

        return attributes

    def caption(
        self,
        node: types.RichBlockCaption | types.RichText | None,
        *,
        syntax: _Syntax,
        path: str,
        tag: str = "figcaption",
    ) -> str:
        # A table caption is plain `RichText`: `pageBlockTable.title` carries no credit.
        if isinstance(node, types.RichBlockCaption):
            content = self.text(
                node.text,
                syntax=_as_html(syntax),
                path=f"{path}.text",
            )

            content += self.cite(
                node,
                syntax=syntax,
                path=path,
            )
        else:
            content = self.text(
                node,
                syntax=_as_html(syntax),
                path=path,
            )

        # A received block always carries its caption and credit, empty when nothing was written.
        return _tag(tag, content=content) if content else ""

    def cite(
        self,
        node: types.RichBlockCaption
        | types.RichBlockBlockQuotation
        | types.RichBlockExpandableBlockQuotation
        | types.RichBlockPullQuotation,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        content = self.text(
            node.credit,
            syntax=_as_html(syntax),
            path=f"{path}.credit",
        )

        return _tag("cite", content=content) if content else ""

    def block(
        self,
        node: types.RichBlock,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        kind = type(node)
        is_html: bool = syntax is not _Syntax.MARKDOWN
        text_path = f"{path}.text"

        if kind is types.RichBlockParagraph:
            if is_html:
                content = self.text(
                    node.text,
                    syntax=syntax,
                    path=text_path,
                )

                return _tag("p", content=content)

            with self._holding_warnings() as held:
                content = self.text(
                    node.text,
                    syntax=syntax,
                    path=text_path,
                )

            if not content or content.startswith((" ", "\t")):
                return _tag(
                    "p",
                    content=self.text(
                        node.text,
                        syntax=_as_html(syntax),
                        path=text_path,
                    ),
                )

            self._release(held)

            return content

        if kind is types.RichBlockSectionHeading:
            if node.size not in range(1, 7):
                msg: str = "Rich heading size must be between 1 and 6"
                raise ValueError(msg)

            content = self.text(
                node.text,
                syntax=syntax,
                path=text_path,
            )

            if is_html:
                return _tag(f"h{node.size}", content=content)

            return f"{'#' * node.size} {content}"

        if kind is types.RichBlockDivider:
            return "<hr/>" if is_html else "---"

        if kind is types.RichBlockPreformatted:
            return self._preformatted(
                self.plain_text(node.text, path=text_path),
                language=node.language or "",
                syntax=syntax,
            )

        if kind is types.RichBlockAnchor:
            return _tag(
                "a",
                content="",
                attributes={"name": node.name},
            )

        if kind is types.RichBlockMathematicalExpression:
            return _tag(
                "tg-math-block",
                content=_verbatim(node.expression, syntax=_as_html(syntax)),
            )

        if kind in (types.RichBlockFooter, types.RichBlockThinking):
            return _tag(
                "footer" if kind is types.RichBlockFooter else "tg-thinking",
                content=self.text(
                    node.text,
                    syntax=_as_html(syntax),
                    path=text_path,
                ),
            )

        if kind is types.RichBlockBlockQuotation:
            return self._block_quotation(
                node,
                syntax=syntax,
                path=path,
            )

        if kind is types.RichBlockButtons:
            content = "".join(
                self.button(
                    button,
                    syntax=_as_html(syntax),
                    path=f"{path}.buttons[{index}]",
                )
                for index, button in enumerate(node.buttons)
            )

            return _tag(
                "tg-button-row",
                content=content,
                attributes={"align": node.align},
            )

        if kind is types.RichBlockExpandableBlockQuotation:
            content = self.text(
                node.text,
                syntax=_as_html(syntax),
                path=text_path,
            )

            content += self.cite(
                node,
                syntax=syntax,
                path=path,
            )

            return _tag(
                "blockquote",
                content=content,
                attributes={"expandable": True},
            )

        if kind is types.RichBlockPullQuotation:
            content = self.text(
                node.text,
                syntax=_as_html(syntax),
                path=text_path,
            )

            content += self.cite(
                node,
                syntax=syntax,
                path=path,
            )

            return _tag("aside", content=content)

        if kind is types.RichBlockDetails:
            summary = self.text(
                node.summary,
                syntax=_as_html(syntax),
                path=f"{path}.summary",
            )

            content = _tag("summary", content=summary)
            content += self.blocks(
                node.blocks,
                syntax=_as_html(syntax),
                path=f"{path}.blocks",
            )

            return _tag(
                "details",
                content=content,
                attributes={"open": node.is_open},
            )

        if kind in (types.RichBlockCollage, types.RichBlockSlideshow):
            content = self.blocks(
                node.blocks,
                syntax=_as_html(syntax),
                path=f"{path}.blocks",
            )

            content += self.caption(
                node.caption,
                syntax=syntax,
                path=f"{path}.caption",
            )

            return _tag(
                "tg-collage" if kind is types.RichBlockCollage else "tg-slideshow",
                content=content,
            )

        if kind is types.RichBlockList:
            return self.list_block(
                node,
                syntax=syntax,
                path=path,
            )

        if kind is types.RichBlockTable:
            return self.table(
                node,
                syntax=syntax,
                path=path,
            )

        if kind is types.RichBlockMap and node.location is None:
            self._warn(
                node,
                path=path,
                reason="the map has no location; retaining its caption",
            )

            return self.caption(
                node.caption,
                syntax=syntax,
                path=f"{path}.caption",
                tag="p",
            )

        if kind is types.RichBlockMap:
            content = _tag(
                "tg-map",
                attributes={
                    "lat": node.location.latitude,
                    "long": node.location.longitude,
                    "zoom": node.zoom,
                },
            )

            caption = self.caption(
                node.caption,
                syntax=syntax,
                path=f"{path}.caption",
            )

            return _tag("figure", content=content + caption) if caption else content

        media = self._media_block(
            node,
            syntax=syntax,
            path=path,
        )

        if media is not None:
            return media

        self._warn(node, path=path)

        return ""

    @staticmethod
    def _preformatted(
        content: str,
        *,
        language: str,
        syntax: _Syntax,
    ) -> str:
        if (
            syntax is not _Syntax.MARKDOWN
            or any(character in language for character in "`\r\n")
            or "\r" in content
        ):
            code = _verbatim(content, syntax=_as_html(syntax))

            if language:
                code = _tag(
                    "code",
                    content=code,
                    attributes={"class": f"language-{language}"},
                )

            return _tag("pre", content=code)

        fence: str = "`" * max(3, _longest_backtick_run(content) + 1)

        return f"{fence}{language}\n{content}\n{fence}"

    def _block_quotation(
        self,
        node: types.RichBlockBlockQuotation,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        cite = self.cite(
            node,
            syntax=syntax,
            path=path,
        )

        blocks_path = f"{path}.blocks"

        if syntax is not _Syntax.MARKDOWN or cite:
            content = self.blocks(
                node.blocks,
                syntax=_as_html(syntax),
                path=blocks_path,
            )

            return _tag("blockquote", content=content + cite)

        content = self.blocks(
            node.blocks,
            syntax=_Syntax.MARKDOWN,
            path=blocks_path,
        )

        return "\n".join(f"> {line}" for line in content.split("\n")) if content else ""

    def _media_block(
        self,
        node: types.RichBlock,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str | None:
        media_types = {
            types.RichBlockPhoto: ("photo", "photo", "img", types.InputMediaPhoto),
            types.RichBlockVideo: ("video", "video", "video", types.InputMediaVideo),
            types.RichBlockAnimation: ("animation", "video", "video", types.InputMediaAnimation),
            types.RichBlockAudio: ("audio", "audio", "audio", types.InputMediaAudio),
            types.RichBlockVoiceNote: ("voice_note", "audio", "audio", types.InputMediaVoiceNote),
            types.RichBlockDocument: (
                "document",
                "document",
                "tg-document",
                types.InputMediaDocument,
            ),
        }

        kind = type(node)

        if kind not in media_types:
            return None

        field, scheme, tag, media_class = media_types[kind]
        alias = self._alias(
            getattr(node, field).file_id,
            media_class=media_class,
        )

        source = f"tg://{scheme}?id={alias}"
        spoiler = getattr(node, "has_spoiler", None)
        caption = self.caption(
            node.caption,
            syntax=syntax,
            path=f"{path}.caption",
        )

        if syntax is _Syntax.MARKDOWN and not caption and not spoiler:
            return f"![]({source})"

        content = _tag(
            tag,
            content=None if tag == "img" else "",
            attributes={
                "src": source,
                "tg-spoiler": spoiler,
            },
        )

        return _tag("figure", content=content + caption) if caption else content

    def _alias(
        self,
        file_id: str,
        *,
        media_class: type[
            types.InputMediaAnimation
            | types.InputMediaAudio
            | types.InputMediaDocument
            | types.InputMediaPhoto
            | types.InputMediaVideo
            | types.InputMediaVoiceNote
        ],
    ) -> str:
        if file_id not in self._media:
            input_media = types.InputRichMessageMedia(
                id=f"media_{len(self._media) + 1}",
                media=media_class(media=file_id),
            )

            self._media[file_id] = input_media

        return self._media[file_id].id

    def list_block(
        self,
        node: types.RichBlockList,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        is_simple = all(
            type(item) is types.RichBlockListItem
            and _is_bullet(item)
            and len(item.blocks) == 1
            and type(item.blocks[0]) is types.RichBlockParagraph
            for item in node.items
        )

        if syntax is _Syntax.MARKDOWN and is_simple:
            return "\n".join(
                self._markdown_list_item(
                    item,
                    path=f"{path}.items[{index}]",
                )
                for index, item in enumerate(node.items)
            )

        # Group consecutive items by list kind, keeping ordered item values and types.
        groups: list[str] = []
        current: list[str] = []
        previous_is_ordered: bool | None = None

        for index, item in enumerate(node.items):
            item_path = f"{path}.items[{index}]"

            if type(item) is not types.RichBlockListItem:
                self._warn(item, path=item_path)
                continue

            is_ordered: bool = not _is_bullet(item)

            if previous_is_ordered is not None and previous_is_ordered != is_ordered:
                groups.append(_tag("ol" if previous_is_ordered else "ul", content="".join(current)))
                current = []

            list_item = self._html_list_item(
                item,
                is_ordered=is_ordered,
                syntax=syntax,
                path=item_path,
            )

            current.append(list_item)

            previous_is_ordered = is_ordered

        if current:
            groups.append(_tag("ol" if previous_is_ordered else "ul", content="".join(current)))

        return "".join(groups)

    def _markdown_list_item(
        self,
        item: types.RichBlockListItem,
        *,
        path: str,
    ) -> str:
        prefix: str = "- "

        if item.has_checkbox:
            prefix += "[x] " if item.is_checked else "[ ] "

        return prefix + self.block(
            item.blocks[0],
            syntax=_Syntax.MARKDOWN,
            path=f"{path}.blocks[0]",
        )

    def _html_list_item(
        self,
        item: types.RichBlockListItem,
        *,
        is_ordered: bool,
        syntax: _Syntax,
        path: str,
    ) -> str:
        content = self.blocks(
            item.blocks,
            syntax=_as_html(syntax),
            path=f"{path}.blocks",
        )

        if item.has_checkbox:
            checkbox = _tag(
                "input",
                attributes={
                    "type": "checkbox",
                    "checked": item.is_checked,
                },
            )

            content = checkbox + content

        value = item.value
        label_number = (item.label or "").rstrip(".")

        if is_ordered and value is None and label_number.isdigit():
            value = int(label_number)

        return _tag(
            "li",
            content=content,
            attributes={
                "value": value if is_ordered else None,
                "type": item.type,
            },
        )

    def table(
        self,
        node: types.RichBlockTable,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        caption = self.caption(
            node.caption,
            syntax=syntax,
            path=f"{path}.caption",
            tag="caption",
        )

        if syntax is _Syntax.MARKDOWN and not caption and self._is_simple_table(node):
            with self._holding_warnings() as held:
                markdown = self._markdown_table(node, path=path)

            if markdown is not None:
                self._release(held)

                return markdown

        content = caption

        for row_index, row in enumerate(node.cells):
            cells = (
                self._html_table_cell(
                    cell,
                    syntax=syntax,
                    path=f"{path}.cells[{row_index}][{column_index}]",
                )
                for column_index, cell in enumerate(row)
            )

            content += _tag("tr", content="".join(cells))

        return _tag(
            "table",
            content=content,
            attributes={
                "bordered": node.is_bordered,
                "striped": node.is_striped,
                "compact": node.is_compact,
            },
        )

    @staticmethod
    def _is_simple_table(node: types.RichBlockTable) -> bool:
        rows = node.cells

        if not rows or not rows[0] or node.is_bordered or node.is_striped or node.is_compact:
            return False

        header = rows[0]

        return all(
            len(row) == len(header)
            and all(
                type(cell) is types.RichBlockTableCell
                and (cell.colspan or 1) == 1
                and (cell.rowspan or 1) == 1
                and cell.valign in (None, "top")
                and bool(cell.is_header) == (row_index == 0)
                and (cell.align or "left") == (header[column_index].align or "left")
                for column_index, cell in enumerate(row)
            )
            for row_index, row in enumerate(rows)
        )

    def _markdown_table(
        self,
        node: types.RichBlockTable,
        *,
        path: str,
    ) -> str | None:
        lines: list[str] = []

        for row_index, row in enumerate(node.cells):
            values = [
                self.text(
                    cell.text,
                    syntax=_Syntax.MARKDOWN,
                    path=f"{path}.cells[{row_index}][{column_index}].text",
                )
                for column_index, cell in enumerate(row)
            ]

            # Inline HTML in cells safely handles pipes in code and links too.
            if any("|" in value.replace("\\|", "") for value in values):
                return None

            lines.append(f"| {' | '.join(values)} |")

            if row_index == 0:
                alignments = (_MARKDOWN_ALIGNMENT[cell.align or "left"] for cell in row)
                lines.append(f"| {' | '.join(alignments)} |")

        return "\n".join(lines)

    def _html_table_cell(
        self,
        cell: types.RichBlockTableCell,
        *,
        syntax: _Syntax,
        path: str,
    ) -> str:
        if type(cell) is not types.RichBlockTableCell:
            self._warn(cell, path=path)

            return ""

        return _tag(
            "th" if cell.is_header else "td",
            content=self.text(
                cell.text,
                syntax=_as_html(syntax),
                path=f"{path}.text",
            ),
            attributes={
                "colspan": cell.colspan if (cell.colspan or 1) > 1 else None,
                "rowspan": cell.rowspan if (cell.rowspan or 1) > 1 else None,
                "align": cell.align,
                "valign": cell.valign,
            },
        )
