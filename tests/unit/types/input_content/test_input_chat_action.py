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

from typing import Final

import pytest

from pyrogram import raw, types

_INTERACTION: Final[str] = '{"v": 1, "a": [{"i": 1, "t": 0.0}]}'


def test_the_base_action_refuses_to_write() -> None:
    with pytest.raises(NotImplementedError):
        types.InputChatAction().write()


def test_emoji_interaction_writes_the_emoticon_the_message_and_the_payload() -> None:
    action = types.InputChatActionEmojiInteraction(
        "👍",
        message_id=1234,
        interaction=_INTERACTION,
    )

    result = action.write()

    assert type(result) is raw.types.SendMessageEmojiInteraction
    assert result == raw.types.SendMessageEmojiInteraction(
        emoticon="👍",
        msg_id=1234,
        interaction=raw.types.DataJSON(data=_INTERACTION),
    )


def test_emoji_interaction_seen_writes_only_the_emoticon() -> None:
    result = types.InputChatActionEmojiInteractionSeen("👍").write()

    assert type(result) is raw.types.SendMessageEmojiInteractionSeen
    assert result == raw.types.SendMessageEmojiInteractionSeen(emoticon="👍")
