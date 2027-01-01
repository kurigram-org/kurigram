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

import pyrogram
from pyrogram import enums, raw, types, utils


class EditStoryPrivacy:
    async def edit_story_privacy(
        self: pyrogram.Client,
        chat_id: int | str,
        story_id: int,
        privacy: enums.StoriesPrivacyRules = enums.StoriesPrivacyRules.PUBLIC,
        allowed_users: list[int | str] | None = None,
        disallowed_users: list[int | str] | None = None,
    ) -> types.Story:
        """Edit the privacy of story.

        .. include:: /_includes/usable-by/users.rst

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            story_id (``int``):
                Story identifier in the chat specified in chat_id.

            privacy (:obj:`~pyrogram.enums.StoriesPrivacyRules`, *optional*):
                Story privacy. Defaults to :obj:`~pyrogram.enums.StoriesPrivacyRules.PUBLIC`.

            allowed_users (List of ``int`` | ``str``, *optional*):
                List of user_id or chat_id of chat users who are allowed to view stories.
                Note: chat_id available only with :obj:`~pyrogram.enums.StoriesPrivacyRules.SELECTED_USERS`.
                Works with :obj:`~pyrogram.enums.StoriesPrivacyRules.CLOSE_FRIENDS`
                and :obj:`~pyrogram.enums.StoriesPrivacyRules.SELECTED_USERS` only

            disallowed_users (List of ``int`` | ``str``, *optional*):
                List of user_id whos disallow to view the stories.
                Note: Works with :obj:`~pyrogram.enums.StoriesPrivacyRules.PUBLIC`
                and :obj:`~pyrogram.enums.StoriesPrivacyRules.CONTACTS` only

        Returns:
            :obj:`~pyrogram.types.Story`: On success, the edited story is returned.

        Example:
            .. code-block:: python

                # Edit story privacy to public
                await app.edit_story_privacy(chat_id, story_id, enums.StoriesPrivacyRules.PUBLIC)

                # Edit the privacy of the story to allow selected users to view the story
                await app.edit_story_privacy(
                    chat_id,
                    story_id,
                    enums.StoriesPrivacyRules.SELECTED_USERS,
                    allowed_users=[123, 456]
                )
        """
        privacy_rules = []

        if not privacy:
            privacy = enums.StoriesPrivacyRules.PUBLIC

        if privacy == enums.StoriesPrivacyRules.PUBLIC:
            privacy_rules.append(raw.types.InputPrivacyValueAllowAll())
            if disallowed_users:
                users = [
                    utils.get_input_user_or_channel(await self.resolve_peer(user_id))
                    for user_id in disallowed_users
                ]
                privacy_rules.append(raw.types.InputPrivacyValueDisallowUsers(users=users))
        elif privacy == enums.StoriesPrivacyRules.CONTACTS:
            privacy_rules = [raw.types.InputPrivacyValueAllowContacts()]
            if disallowed_users:
                users = [
                    utils.get_input_user_or_channel(await self.resolve_peer(user_id))
                    for user_id in disallowed_users
                ]
                privacy_rules.append(raw.types.InputPrivacyValueDisallowUsers(users=users))
        elif privacy == enums.StoriesPrivacyRules.CLOSE_FRIENDS:
            privacy_rules = [raw.types.InputPrivacyValueAllowCloseFriends()]
            if allowed_users:
                users = [
                    utils.get_input_user_or_channel(await self.resolve_peer(user_id))
                    for user_id in allowed_users
                ]
                privacy_rules.append(raw.types.InputPrivacyValueAllowUsers(users=users))
        elif privacy == enums.StoriesPrivacyRules.SELECTED_USERS:
            _allowed_users = []
            _allowed_chats = []

            if allowed_users:
                for user in allowed_users:
                    peer = await self.resolve_peer(user)
                    if isinstance(peer, utils.PEERS_WITH_A_USER_ID):
                        _allowed_users.append(utils.get_input_user_or_channel(peer))
                    elif isinstance(
                        peer,
                        (raw.types.InputPeerChat, *utils.PEERS_WITH_A_CHANNEL_ID),
                    ):
                        _allowed_chats.append(utils.get_raw_peer_id(peer))

            if _allowed_users:
                privacy_rules.append(raw.types.InputPrivacyValueAllowUsers(users=_allowed_users))
            if _allowed_chats:
                privacy_rules.append(
                    raw.types.InputPrivacyValueAllowChatParticipants(chats=_allowed_chats)
                )

        r = await self.invoke(
            raw.functions.stories.EditStory(
                peer=await self.resolve_peer(chat_id),
                id=story_id,
                privacy_rules=privacy_rules,
            )
        )

        for i in r.updates:
            if isinstance(i, raw.types.UpdateStory):
                return await types.Story._parse(
                    self, i.story, i.peer, {i.id: i for i in r.users}, {i.id: i for i in r.chats}
                )

        raise ValueError("The response contains no story update")
