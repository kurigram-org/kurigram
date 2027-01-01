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
from pyrogram import enums, raw, utils


class SetMySettings:
    async def set_my_settings(
        self: pyrogram.Client,
        *,
        supports_inline_queries: bool | None = None,
        inline_query_placeholder: str | None = None,
        needs_inline_query_location: bool | None = None,
        inline_feedback_share_denominator: int | None = None,
        can_join_groups: bool | None = None,
        can_read_all_group_messages: bool | None = None,
        can_connect_to_business: bool | None = None,
        can_manage_bots: bool | None = None,
        supports_guest_queries: bool | None = None,
        supports_join_request_queries: bool | None = None,
        has_topics_enabled: bool | None = None,
        allows_users_to_create_topics: bool | None = None,
        has_topic_sidebar: bool | None = None,
        can_communicate_with_bots: bool | None = None,
        callback_query_mode: enums.CallbackQueryMode | None = None,
        for_my_bot: int | str | None = None,
    ) -> bool:
        """Use this method to change the settings of the bot. Settings that aren't specified remain unchanged.

        .. note::

            If the current account is a user, can be called only if the ``for_my_bot`` has ``can_be_edited`` property set to *True*.

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            supports_inline_queries (``bool``, *optional*):
                Pass *True* to enable `inline mode <https://core.telegram.org/bots/api#inline-mode>`__ for the bot or *False* to disable it.

            inline_query_placeholder (``str``, *optional*):
                New placeholder for inline queries, which is shown in the input field after the bot's username.
                Pass an empty string to use the default placeholder.

            needs_inline_query_location (``bool``, *optional*):
                Pass *True* to request the location of the user with every inline query to the bot or *False* to stop requesting it.

            inline_feedback_share_denominator (``int``, *optional*):
                Denominator of the share of :obj:`~pyrogram.types.ChosenInlineResult` received by the bot; the bot receives 1 out of ``inline_feedback_share_denominator`` chosen results.
                Must be one of 1, 10, 100, or 1000. Pass 0 to stop receiving chosen inline results.

            can_join_groups (``bool``, *optional*):
                Pass *True* to allow adding the bot to groups or *False* to disallow it.

            can_read_all_group_messages (``bool``, *optional*):
                Pass *True* to disable `privacy mode <https://core.telegram.org/bots/features#privacy-mode>`__ for the bot or *False* to enable it.

            can_connect_to_business (``bool``, *optional*):
                Pass *True* to allow connecting the bot to user accounts to manage them or *False* to disallow it.

            can_manage_bots (``bool``, *optional*):
                Pass *True* to allow creating other bots that will be controlled by the bot or *False* to disallow it.

            supports_guest_queries (``bool``, *optional*):
                Pass *True* to allow guest queries to the bot from chats it isn't a member of or *False* to disallow them.

            supports_join_request_queries (``bool``, *optional*):
                Pass *True* to allow assigning the bot to process join request queries or *False* to disallow it.

            has_topics_enabled (``bool``, *optional*):
                Pass *True* to enable forum topic mode in private chats with the bot or *False* to disable it.

            allows_users_to_create_topics (``bool``, *optional*):
                Pass *True* to allow users to create and delete topics in private chats with the bot or *False* to disallow it.

            has_topic_sidebar (``bool``, *optional*):
                Pass *True* to show topics in private chats with the bot in a sidebar or *False* to stop showing them in a sidebar.

            can_communicate_with_bots (``bool``, *optional*):
                Pass *True* to allow the bot to communicate with other bots in groups, private chats, and through business accounts or *False* to disallow it.

            callback_query_mode (:obj:`~pyrogram.enums.CallbackQueryMode`, *optional*):
                Mode in which the bot receives :obj:`~pyrogram.types.CallbackQuery` from buttons in messages sent by the bot.

            for_my_bot (``int`` | ``str``, *optional*):
                Unique identifier (int) or username (str) of the bot whose settings are changed, instead of the current user's.

        Returns:
            ``bool``: *True* on success.

        Example:
            .. code-block:: python

                await app.set_my_settings(
                    can_join_groups=False,
                    callback_query_mode=enums.CallbackQueryMode.AUTO,
                )
        """
        await self.invoke(
            raw.functions.bots.SetBotSettings(
                bot=utils.get_input_user_or_channel(await self.resolve_peer(for_my_bot))
                if for_my_bot
                else None,
                inline_mode=supports_inline_queries,
                inline_placeholder=inline_query_placeholder,
                inline_geo=needs_inline_query_location,
                inline_feedback=inline_feedback_share_denominator,
                # The server stores the inverse flag, "no chats". `None` stays `None`, so an unset setting is left unchanged.
                nochats=None if can_join_groups is None else not can_join_groups,
                chat_history=can_read_all_group_messages,
                business=can_connect_to_business,
                can_manage_bots=can_manage_bots,
                guestchat=supports_guest_queries,
                guard=supports_join_request_queries,
                forum_view=has_topics_enabled,
                forum_can_manage_topics=allows_users_to_create_topics,
                forum_sidebar=has_topic_sidebar,
                bot_to_bot_communication_mode=can_communicate_with_bots,
                callback_mode=None if callback_query_mode is None else callback_query_mode.value,
            )
        )

        return True
