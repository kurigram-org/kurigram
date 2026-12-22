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

from typing import TYPE_CHECKING

import pyrogram
from pyrogram import raw, types, utils

from ..object import Object

if TYPE_CHECKING:
    from datetime import datetime


class ChecklistTask(Object):
    """Describes a task in a checklist.

    Parameters:
        id (``int``):
            Unique identifier of the task.

        text (``str``):
            Text of the task.

        entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
            Entities in the text of the task.
            May contain only Bold, Italic, Underline, Strikethrough, Spoiler, CustomEmoji, Url, EmailAddress, Mention, Hashtag, Cashtag and PhoneNumber entities.

        completed_by (:obj:`~pyrogram.types.Chat`, *optional*):
            The user or chat that completed the task.
            None if the task isn't completed.

        completion_date (:py:obj:`~datetime.datetime`, *optional*):
            Date when the task was completed.
            None if the task isn't completed.
    """

    def __init__(
        self,
        *,
        id: int,
        text: str,
        entities: list[types.MessageEntity] | None = None,
        completed_by: types.Chat | None = None,
        completion_date: datetime | None = None,
    ):
        super().__init__()

        self.id = id
        self.text = text
        self.entities = entities
        self.completed_by = completed_by
        self.completion_date = completion_date

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        item: raw.types.TodoItem,
        completion: raw.types.TodoCompletion | None,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
    ) -> ChecklistTask:
        text, entities = (await utils.parse_text_with_entities(client, item.title, users)).values()

        completed_by_peer_id = utils.get_raw_peer_id(getattr(completion, "completed_by", None))
        raw_completed_by: raw.base.User | raw.base.Chat | None = users.get(
            completed_by_peer_id
        ) or chats.get(completed_by_peer_id)

        return ChecklistTask(
            id=item.id,
            text=text,
            entities=entities,
            completed_by=await types.Chat._parse_chat(client, raw_completed_by)
            if raw_completed_by is not None
            else None,
            completion_date=utils.timestamp_to_datetime(getattr(completion, "date", None)),
        )
