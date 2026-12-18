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

import html
import logging
import re
from html.parser import HTMLParser

import pyrogram
from pyrogram import raw, types
from pyrogram.enums import MessageEntityType
from pyrogram.errors import PeerIdInvalid

from . import utils

log = logging.getLogger(__name__)


class Parser(HTMLParser):
    # TODO: <span class="tg-spoiler"> <pre><code class="language-...">
    MENTION_RE = re.compile(r"tg://user\?id=(\d+)")

    def __init__(self, client: pyrogram.Client):
        super().__init__()

        self.client = client

        self.text = ""
        self.entities = []
        self.tag_entities = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        extra = {}

        if tag in ["b", "strong"]:
            entity = raw.types.MessageEntityBold
        elif tag in ["i", "em"]:
            entity = raw.types.MessageEntityItalic
        elif tag in ["u", "ins"]:
            entity = raw.types.MessageEntityUnderline
        elif tag in ["s", "del", "strike"]:
            entity = raw.types.MessageEntityStrike
        elif tag == "blockquote":
            entity = raw.types.MessageEntityBlockquote
            extra["collapsed"] = "expandable" in attrs
        elif tag == "code":
            entity = raw.types.MessageEntityCode
        elif tag == "pre":
            entity = raw.types.MessageEntityPre
            extra["language"] = attrs.get("language", "")
        elif tag in ["spoiler", "tg-spoiler"]:
            entity = raw.types.MessageEntitySpoiler
        elif tag == "a":
            url = attrs.get("href", "")

            mention = Parser.MENTION_RE.match(url)

            if mention:
                entity = raw.types.InputMessageEntityMentionName
                extra["user_id"] = int(mention.group(1))
            elif url.startswith("mailto:"):
                entity = raw.types.MessageEntityEmail
            else:
                entity = raw.types.MessageEntityTextUrl
                extra["url"] = url
        elif tag in ["emoji", "tg-emoji"]:
            entity = raw.types.MessageEntityCustomEmoji
            custom_emoji_id = attrs.get("emoji-id") if tag == "tg-emoji" else attrs.get("id")
            extra["document_id"] = int(custom_emoji_id)
        elif tag == "tg-time":
            entity = raw.types.MessageEntityFormattedDate
            extra["date"] = int(attrs.get("unix"))
            date_time_format = attrs.get("format", "")

            extra["relative"] = False
            extra["short_time"] = False
            extra["long_time"] = False
            extra["short_date"] = False
            extra["long_date"] = False
            extra["day_of_week"] = False

            if date_time_format:
                if not re.fullmatch(r"r|w?[dD]?[tT]?", date_time_format):
                    raise ValueError(f"Invalid date-time format string: '{date_time_format}'")

                if date_time_format == "r":
                    extra["relative"] = True
                else:
                    if "w" in date_time_format:
                        extra["day_of_week"] = True

                    if "d" in date_time_format:
                        extra["short_date"] = True
                    elif "D" in date_time_format:
                        extra["long_date"] = True

                    if "t" in date_time_format:
                        extra["short_time"] = True
                    elif "T" in date_time_format:
                        extra["long_time"] = True
        else:
            return

        if tag not in self.tag_entities:
            self.tag_entities[tag] = []

        self.tag_entities[tag].append(entity(offset=len(self.text), length=0, **extra))

    def handle_data(self, data):
        data = html.unescape(data)

        for entities in self.tag_entities.values():
            for entity in entities:
                entity.length += len(data)

        self.text += data

    def handle_endtag(self, tag):
        try:
            self.entities.append(self.tag_entities[tag].pop())
        except (KeyError, IndexError):
            line, offset = self.getpos()
            offset += 1

            log.debug("Unmatched closing tag </%s> at line %s:%s", tag, line, offset)
        else:
            if not self.tag_entities[tag]:
                self.tag_entities.pop(tag)

    def error(self, message):
        pass


class HTML:
    def __init__(self, client: pyrogram.Client | None):
        self.client = client

    async def parse(self, text: str) -> dict:
        # Strip whitespaces from the beginning and the end, but preserve closing tags
        text = re.sub(r"^\s*(<[\w<>=\s\"]*>)\s*", r"\1", text)
        text = re.sub(r"\s*(</[\w</>]*>)\s*$", r"\1", text)

        parser = Parser(self.client)
        parser.feed(utils.add_surrogates(text))
        parser.close()

        if parser.tag_entities:
            unclosed_tags = []

            for tag, entities in parser.tag_entities.items():
                unclosed_tags.append(f"<{tag}> (x{len(entities)})")

            log.info("Unclosed tags: %s", ", ".join(unclosed_tags))

        entities = []

        for entity in parser.entities:
            if isinstance(entity, raw.types.InputMessageEntityMentionName):
                try:
                    if self.client is not None:
                        entity.user_id = await self.client.resolve_peer(entity.user_id)
                except PeerIdInvalid:
                    continue

            entities.append(entity)

        # Remove zero-length entities
        entities = list(filter(lambda x: x.length > 0, entities))

        return {
            "message": utils.remove_surrogates(parser.text),
            "entities": sorted(entities, key=lambda e: e.offset) or None,
        }

    @staticmethod
    def unparse(text: str, entities: list[types.MessageEntity]) -> str:
        def parse_one(entity: types.MessageEntity):
            """Return the (start_tag, end_tag) pair for an entity, or `None`."""
            entity_type = entity.type

            if entity_type in (
                MessageEntityType.BOLD,
                MessageEntityType.ITALIC,
                MessageEntityType.UNDERLINE,
                MessageEntityType.STRIKETHROUGH,
            ):
                name = entity_type.name[0].lower()
                start_tag = f"<{name}>"
                end_tag = f"</{name}>"
            elif entity_type == MessageEntityType.PRE:
                language = getattr(entity, "language", "") or ""
                if language:
                    start_tag = f'<pre language="{html.escape(language, quote=True)}">'
                else:
                    start_tag = "<pre>"
                end_tag = "</pre>"
            elif entity_type == MessageEntityType.BLOCKQUOTE:
                expandable = getattr(entity, "expandable", False)
                start_tag = f"<blockquote{' expandable' if expandable else ''}>"
                end_tag = "</blockquote>"
            elif entity_type in (
                MessageEntityType.CODE,
                MessageEntityType.SPOILER,
            ):
                name = entity_type.name.lower()
                start_tag = f"<{name}>"
                end_tag = f"</{name}>"
            elif entity_type == MessageEntityType.TEXT_LINK:
                url = html.escape(entity.url or "", quote=True)
                start_tag = f'<a href="{url}">'
                end_tag = "</a>"
            elif entity_type == MessageEntityType.TEXT_MENTION:
                user = entity.user
                start_tag = f'<a href="tg://user?id={user.id}">'
                end_tag = "</a>"
            elif entity_type == MessageEntityType.CUSTOM_EMOJI:
                custom_emoji_id = entity.custom_emoji_id
                start_tag = f'<tg-emoji emoji-id="{custom_emoji_id}">'
                end_tag = "</tg-emoji>"
            elif entity_type == MessageEntityType.DATE_TIME:
                unix_time = entity.unix_time
                date_time_format = entity.date_time_format

                if date_time_format:
                    date_time_format = html.escape(date_time_format, quote=True)
                    start_tag = f'<tg-time unix="{unix_time}" format="{date_time_format}">'
                else:
                    start_tag = f'<tg-time unix="{unix_time}">'

                end_tag = "</tg-time>"
            else:
                return None

            return start_tag, end_tag

        text = utils.add_surrogates(text)

        # Entities are not guaranteed to nest: a bold range and an italic range can
        #  overlap partially, which HTML cannot express with one pair of tags each.
        #  Splitting the text at every entity boundary and opening or closing tags
        #  per segment keeps the output well formed for overlapping ranges too, at
        #  the cost of repeating a tag where a range continues past another one.
        spans = []
        for index, entity in enumerate(entities):
            tags = parse_one(entity)
            if tags is None:
                continue

            start = min(max(entity.offset, 0), len(text))
            end = min(max(entity.offset + entity.length, 0), len(text))
            if end <= start:
                continue

            spans.append((start, end, index, tags))

        if not spans:
            return utils.remove_surrogates(html.escape(text))

        # Outermost first where ranges share a start, so nested entities open in
        #  the order they were given and close in reverse.
        spans.sort(key=lambda span: (span[0], -span[1], span[2]))

        boundaries = sorted(
            {0, len(text), *(span[0] for span in spans), *(span[1] for span in spans)}
        )

        parts = []
        open_spans: list = []
        for segment_start, segment_end in zip(boundaries, boundaries[1:], strict=False):
            active = [span for span in spans if span[0] <= segment_start < span[1]]

            common = 0
            while (
                common < len(open_spans)
                and common < len(active)
                and open_spans[common] is active[common]
            ):
                common += 1

            for span in reversed(open_spans[common:]):
                parts.append(span[3][1])
            for span in active[common:]:
                parts.append(span[3][0])
            open_spans = active

            parts.append(html.escape(text[segment_start:segment_end]))

        for span in reversed(open_spans):
            parts.append(span[3][1])

        return utils.remove_surrogates("".join(parts))
