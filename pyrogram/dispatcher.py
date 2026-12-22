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

import asyncio
import inspect
import logging
import threading
from typing import Any

import pyrogram
from pyrogram import raw, utils
from pyrogram.handlers import (
    BusinessConnectionHandler,
    BusinessMessageHandler,
    CallbackQueryHandler,
    ChatBoostHandler,
    ChatJoinRequestHandler,
    ChatMemberUpdatedHandler,
    ChosenInlineResultHandler,
    DeletedBusinessMessagesHandler,
    DeletedMessagesHandler,
    EditedBusinessMessageHandler,
    EditedMessageHandler,
    ErrorHandler,
    GuestMessageHandler,
    Handler,
    InlineQueryHandler,
    ManagedBotUpdatedHandler,
    MessageHandler,
    MessageReactionCountHandler,
    MessageReactionHandler,
    PollHandler,
    PreCheckoutQueryHandler,
    PurchasedPaidMediaHandler,
    RawUpdateHandler,
    SharedWidgetQueryHandler,
    ShippingQueryHandler,
    StoppedMessageGenerationHandler,
    StoryHandler,
    UserStatusHandler,
    WidgetQueryHandler,
)
from pyrogram.raw.types import (
    UpdateBotBusinessConnect,
    UpdateBotCallbackQuery,
    UpdateBotChatBoost,
    UpdateBotChatInviteRequester,
    UpdateBotDeleteBusinessMessage,
    UpdateBotEditBusinessMessage,
    UpdateBotGuestChatQuery,
    UpdateBotInlineQuery,
    UpdateBotInlineSend,
    UpdateBotMessageReaction,
    UpdateBotMessageReactions,
    UpdateBotNewBusinessMessage,
    UpdateBotPrecheckoutQuery,
    UpdateBotPurchasedPaidMedia,
    UpdateBotShippingQuery,
    UpdateBotWidgetCopyQuery,
    UpdateBotWidgetQuery,
    UpdateBusinessBotCallbackQuery,
    UpdateChannelParticipant,
    UpdateChannelUserTyping,
    UpdateChatParticipant,
    UpdateChatUserTyping,
    UpdateDeleteChannelMessages,
    UpdateDeleteEphemeralMessages,
    UpdateDeleteMessages,
    UpdateEditChannelMessage,
    UpdateEditEphemeralMessage,
    UpdateEditMessage,
    UpdateEphemeralBotCallbackQuery,
    UpdateInlineBotCallbackQuery,
    UpdateInlineBotWidgetQuery,
    UpdateManagedBot,
    UpdateMessagePoll,
    UpdateMessagePollVote,
    UpdateNewChannelMessage,
    UpdateNewEphemeralMessage,
    UpdateNewMessage,
    UpdateNewScheduledMessage,
    UpdateStory,
    UpdateUserStatus,
    UpdateUserTyping,
)

log = logging.getLogger(__name__)


class Dispatcher:
    NEW_MESSAGE_UPDATES = (
        UpdateNewMessage,
        UpdateNewChannelMessage,
        UpdateNewScheduledMessage,
        UpdateNewEphemeralMessage,
    )
    EDIT_MESSAGE_UPDATES = (UpdateEditMessage, UpdateEditChannelMessage, UpdateEditEphemeralMessage)
    DELETE_MESSAGES_UPDATES = (
        UpdateDeleteMessages,
        UpdateDeleteChannelMessages,
        UpdateDeleteEphemeralMessages,
    )
    CALLBACK_QUERY_UPDATES = (
        UpdateBotCallbackQuery,
        UpdateInlineBotCallbackQuery,
        UpdateBusinessBotCallbackQuery,
        UpdateEphemeralBotCallbackQuery,
    )
    CHAT_MEMBER_UPDATES = (UpdateChatParticipant, UpdateChannelParticipant)
    USER_STATUS_UPDATES = (UpdateUserStatus,)
    BOT_INLINE_QUERY_UPDATES = (UpdateBotInlineQuery,)
    WIDGET_QUERY_UPDATES = (UpdateBotWidgetQuery, UpdateInlineBotWidgetQuery)
    SHARED_WIDGET_QUERY_UPDATES = (UpdateBotWidgetCopyQuery,)
    POLL_UPDATES = (UpdateMessagePoll, UpdateMessagePollVote)
    CHOSEN_INLINE_RESULT_UPDATES = (UpdateBotInlineSend,)
    CHAT_JOIN_REQUEST_UPDATES = (UpdateBotChatInviteRequester,)
    NEW_STORY_UPDATES = (UpdateStory,)
    PRE_CHECKOUT_QUERY_UPDATES = (UpdateBotPrecheckoutQuery,)
    SHIPPING_QUERY_UPDATES = (UpdateBotShippingQuery,)
    MESSAGE_REACTION_UPDATES = (UpdateBotMessageReaction,)
    MESSAGE_REACTION_COUNT_UPDATES = (UpdateBotMessageReactions,)
    CHAT_BOOST_UPDATES = (UpdateBotChatBoost,)
    PURCHASED_PAID_MEDIA_UPDATES = (UpdateBotPurchasedPaidMedia,)
    BUSINESS_CONNECTION_UPDATES = (UpdateBotBusinessConnect,)
    NEW_BUSINESS_MESSAGE_UPDATES = (UpdateBotNewBusinessMessage,)
    EDITED_BUSINESS_MESSAGE_UPDATES = (UpdateBotEditBusinessMessage,)
    DELETED_BUSINESS_MESSAGES_UPDATES = (UpdateBotDeleteBusinessMessage,)
    MANAGED_BOT_UPDATES = (UpdateManagedBot,)
    GUEST_MESSAGE_UPDATES = (UpdateBotGuestChatQuery,)
    USER_TYPING_UPDATES = (UpdateUserTyping, UpdateChatUserTyping, UpdateChannelUserTyping)

    def __init__(self, client: pyrogram.Client):
        self.client = client

        self.handler_worker_tasks: list[asyncio.Task[None]] = []

        self.updates_queue: asyncio.Queue[
            tuple[raw.base.Update, dict[int, raw.base.User], dict[int, raw.base.Chat]] | None
        ] = asyncio.Queue()
        self.groups: dict[int, list[Handler[Any]]] = {}

        # `add_handler` is called from whatever thread the caller happens to be on, and every
        #  writer below reads `groups`, copies it and rebinds the attribute. Without this two
        #  threads read the same mapping and the second rebind drops the first one's handler:
        #  two threads registering 500 each ended with 551 of 1000. A `threading.Lock` rather
        #  than an `asyncio` one because none of these methods is a coroutine and a loop need
        #  not exist yet.
        self._groups_lock = threading.Lock()

        self._accepting_updates: bool = False

        async def message_parser(update, users, chats):
            return (
                await pyrogram.types.Message._parse(
                    self.client,
                    update.message,
                    users,
                    chats,
                    is_scheduled=isinstance(update, UpdateNewScheduledMessage),
                    replies=0 if getattr(update, "connection_id", None) else 1,
                    business_connection_id=getattr(update, "connection_id", None),
                    guest_query_id=getattr(update, "query_id", None),
                    raw_reply_to_message=getattr(update, "reply_to_message", None),
                ),
                MessageHandler,
            )

        async def edited_message_parser(update, users, chats):
            # Edited messages are parsed the same way as new messages, but the handler is different
            parsed, _ = await message_parser(update, users, chats)

            return (parsed, EditedMessageHandler)

        async def deleted_messages_parser(update, users, chats):
            return (
                await utils.parse_deleted_messages(self.client, update, users, chats),
                DeletedMessagesHandler,
            )

        async def callback_query_parser(update, users, chats):
            return (
                await pyrogram.types.CallbackQuery._parse(self.client, update, users, chats),
                CallbackQueryHandler,
            )

        async def user_status_parser(update, users, chats):
            return (pyrogram.types.User._parse_user_status(self.client, update), UserStatusHandler)

        async def inline_query_parser(update, users, chats):
            return (
                await pyrogram.types.InlineQuery._parse(self.client, update, users),
                InlineQueryHandler,
            )

        async def widget_query_parser(update, users, chats):
            return (
                await pyrogram.types.WidgetQuery._parse(self.client, update, users, chats),
                WidgetQueryHandler,
            )

        async def shared_widget_query_parser(update, users, chats):
            return (
                await pyrogram.types.SharedWidgetQuery._parse(self.client, update, users, chats),
                SharedWidgetQueryHandler,
            )

        async def poll_parser(update, users, chats):
            return (
                await pyrogram.types.Poll._parse_update(self.client, update, users, chats),
                PollHandler,
            )

        async def chosen_inline_result_parser(update, users, chats):
            return (
                await pyrogram.types.ChosenInlineResult._parse(self.client, update, users),
                ChosenInlineResultHandler,
            )

        async def chat_member_updated_parser(update, users, chats):
            return (
                await pyrogram.types.ChatMemberUpdated._parse(self.client, update, users, chats),
                ChatMemberUpdatedHandler,
            )

        async def chat_join_request_parser(update, users, chats):
            return (
                await pyrogram.types.ChatJoinRequest._parse(self.client, update, users, chats),
                ChatJoinRequestHandler,
            )

        async def story_parser(update, users, chats):
            return (
                await pyrogram.types.Story._parse(
                    self.client, update.story, update.peer, users, chats
                ),
                StoryHandler,
            )

        async def pre_checkout_query_parser(update, users, chats):
            return (
                await pyrogram.types.PreCheckoutQuery._parse(self.client, update, users),
                PreCheckoutQueryHandler,
            )

        async def shipping_query_parser(update, users, chats):
            return (
                await pyrogram.types.ShippingQuery._parse(self.client, update, users),
                ShippingQueryHandler,
            )

        async def message_reaction_parser(update, users, chats):
            return (
                await pyrogram.types.MessageReactionUpdated._parse(
                    self.client, update, users, chats
                ),
                MessageReactionHandler,
            )

        async def message_reaction_count_parser(update, users, chats):
            return (
                await pyrogram.types.MessageReactionCountUpdated._parse(
                    self.client, update, users, chats
                ),
                MessageReactionCountHandler,
            )

        async def chat_boost_parser(update, users, chats):
            return (
                await pyrogram.types.ChatBoostUpdated._parse(self.client, update, users, chats),
                ChatBoostHandler,
            )

        async def purchased_paid_media_parser(update, users, chats):
            return (
                await pyrogram.types.PurchasedPaidMedia._parse(self.client, update, users),
                PurchasedPaidMediaHandler,
            )

        async def business_connection_parser(update, users, chats):
            return (
                await pyrogram.types.BusinessConnection._parse(self.client, update, users),
                BusinessConnectionHandler,
            )

        async def business_message_parser(update, users, chats):
            # Business messages are parsed the same way as regular messages, but the handler is different
            parsed, _ = await message_parser(update, users, chats)

            return (parsed, BusinessMessageHandler)

        async def edited_business_message_parser(update, users, chats):
            # Edited messages are parsed the same way as regular messages, but the handler is different
            parsed, _ = await message_parser(update, users, chats)

            return (parsed, EditedBusinessMessageHandler)

        async def deleted_business_messages_parser(update, users, chats):
            # Deleted messages are parsed the same way as regular messages, but the handler is different
            parsed, _ = await deleted_messages_parser(update, users, chats)

            return (
                parsed,
                DeletedBusinessMessagesHandler,
            )

        async def managed_bot_parser(update, users, chats):
            return (
                await pyrogram.types.ManagedBotUpdated._parse(self.client, update, users),
                ManagedBotUpdatedHandler,
            )

        async def guest_message_parser(update, users, chats):
            # Guest messages are parsed the same way as new messages, but the handler is different
            # Pre-parse referenced messages so they get cached before the main message
            for ref in update.reference_messages or []:
                await pyrogram.types.Message._parse(self.client, ref, users, chats)

            parsed, _ = await message_parser(update, users, chats)

            return (parsed, GuestMessageHandler)

        async def user_typing_parser(
            update: raw.types.UpdateUserTyping
            | raw.types.UpdateChatUserTyping
            | raw.types.UpdateChannelUserTyping,
            users: dict[int, raw.base.User],
            chats: dict[int, raw.base.User],
        ):
            if isinstance(update.action, raw.types.SendMessageStopDraftAction):
                return (
                    await pyrogram.types.MessageGenerationStopped._parse(
                        self.client, update, users, chats
                    ),
                    StoppedMessageGenerationHandler,
                )
            return (None, type(None))

        self.update_parsers = {
            Dispatcher.NEW_MESSAGE_UPDATES: message_parser,
            Dispatcher.EDIT_MESSAGE_UPDATES: edited_message_parser,
            Dispatcher.DELETE_MESSAGES_UPDATES: deleted_messages_parser,
            Dispatcher.CALLBACK_QUERY_UPDATES: callback_query_parser,
            Dispatcher.USER_STATUS_UPDATES: user_status_parser,
            Dispatcher.BOT_INLINE_QUERY_UPDATES: inline_query_parser,
            Dispatcher.WIDGET_QUERY_UPDATES: widget_query_parser,
            Dispatcher.SHARED_WIDGET_QUERY_UPDATES: shared_widget_query_parser,
            Dispatcher.POLL_UPDATES: poll_parser,
            Dispatcher.CHOSEN_INLINE_RESULT_UPDATES: chosen_inline_result_parser,
            Dispatcher.CHAT_MEMBER_UPDATES: chat_member_updated_parser,
            Dispatcher.CHAT_JOIN_REQUEST_UPDATES: chat_join_request_parser,
            Dispatcher.NEW_STORY_UPDATES: story_parser,
            Dispatcher.PRE_CHECKOUT_QUERY_UPDATES: pre_checkout_query_parser,
            Dispatcher.SHIPPING_QUERY_UPDATES: shipping_query_parser,
            Dispatcher.MESSAGE_REACTION_UPDATES: message_reaction_parser,
            Dispatcher.MESSAGE_REACTION_COUNT_UPDATES: message_reaction_count_parser,
            Dispatcher.CHAT_BOOST_UPDATES: chat_boost_parser,
            Dispatcher.PURCHASED_PAID_MEDIA_UPDATES: purchased_paid_media_parser,
            Dispatcher.BUSINESS_CONNECTION_UPDATES: business_connection_parser,
            Dispatcher.NEW_BUSINESS_MESSAGE_UPDATES: business_message_parser,
            Dispatcher.EDITED_BUSINESS_MESSAGE_UPDATES: edited_business_message_parser,
            Dispatcher.DELETED_BUSINESS_MESSAGES_UPDATES: deleted_business_messages_parser,
            Dispatcher.MANAGED_BOT_UPDATES: managed_bot_parser,
            Dispatcher.GUEST_MESSAGE_UPDATES: guest_message_parser,
            Dispatcher.USER_TYPING_UPDATES: user_typing_parser,
        }

        self.update_parsers = {
            key: value for key_tuple, value in self.update_parsers.items() for key in key_tuple
        }

    # Rebuilds the queue for the loop about to run it. Why, on
    #  `Client._rebuild_loop_bound_state`.
    def _rebuild_loop_bound_state(self) -> None:
        self.updates_queue = asyncio.Queue()

    async def start(self):
        self._rebuild_loop_bound_state()

        # Open before `start_handler`, not when the workers exist: an update arriving while it
        #  runs is delivered once they start, and its `pts` is already saved by then.
        self._accepting_updates = not self.client.no_updates

        if callable(self.client.start_handler):
            try:
                await self.client.start_handler(self.client)
            except Exception as e:
                log.exception(e)

        if not self.client.no_updates:
            for _ in range(self.client.workers):
                self.handler_worker_tasks.append(asyncio.create_task(self.handler_worker()))

            log.info("Started %s HandlerTasks", self.client.workers)

            if not self.client.skip_updates:
                await self.client.recover_gaps()

    async def stop(self, clear_handlers: bool = True):
        if callable(self.client.stop_handler):
            try:
                await self.client.stop_handler(self.client)
            except Exception as e:
                log.exception(e)

        if not self.client.no_updates:
            # Closed before the sentinels go in, so `enqueue` drops what arrives from here on
            #  instead of queueing it behind them for no worker.
            self._accepting_updates = False

            for _ in range(self.client.workers):
                self.updates_queue.put_nowait(None)

            for handler_worker_task in self.handler_worker_tasks:
                await handler_worker_task

            self.handler_worker_tasks.clear()

            if clear_handlers:
                with self._groups_lock:
                    self.groups = {}

            log.info("Stopped %s HandlerTasks", self.client.workers)

    def enqueue(
        self,
        update: raw.base.Update,
        *,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
    ) -> None:
        # Only `start()` spawns the workers that drain the queue, so a client that only called
        #  `connect()` queued every update forever. Nothing is lost by dropping: `start()`
        #  replaces the queue, so a packet put before it never reached a worker either.
        if not self._accepting_updates:
            return

        self.updates_queue.put_nowait((update, users, chats))

    def add_handler(self, handler: Handler[Any], group: int) -> None:
        with self._groups_lock:
            groups = self._copy_groups()
            groups.setdefault(group, []).append(handler)

            self.groups = dict(sorted(groups.items()))

    def remove_handler(self, handler: Handler[Any], group: int) -> None:
        with self._groups_lock:
            if group not in self.groups:
                raise ValueError(f"Group {group} does not exist. Handler was not removed.")

            groups = self._copy_groups()
            groups[group].remove(handler)

            if not groups[group]:
                del groups[group]

            self.groups = groups

    def _copy_groups(self) -> dict[int, list[Handler[Any]]]:
        """A copy the registration methods edit, so a dispatching worker keeps the old one."""
        return {group: list(handlers) for group, handlers in self.groups.items()}

    async def handler_worker(self) -> None:
        while True:
            packet = await self.updates_queue.get()

            if packet is None:
                break

            try:
                update, users, chats = packet
                parser = self.update_parsers.get(type(update), None)

                # Telegram lists `userEmpty` or `chatEmpty` for an id with nothing behind it,
                #  and the parsers reject both, so the whole update was dropped. Parsers see
                #  them as missing; raw handlers still get them, as `RawUpdateHandler` documents.
                parsed_users = {
                    user_id: user
                    for user_id, user in users.items()
                    if not isinstance(user, raw.types.UserEmpty)
                }
                parsed_chats = {
                    chat_id: chat
                    for chat_id, chat in chats.items()
                    if not isinstance(chat, raw.types.ChatEmpty)
                }
                parsed_update, handler_type = (
                    await parser(update, parsed_users, parsed_chats)
                    if parser is not None
                    else (None, type(None))
                )
                # A parser stores the users and chats it fetches in the dicts it reads, and raw
                #  handlers get them too. The copies lack only the empty entries, which stay.
                users.update(parsed_users)
                chats.update(parsed_chats)

                for group in self.groups.values():
                    for handler in group:
                        if isinstance(handler, ErrorHandler):
                            continue

                        args: tuple[Any, ...] | None = None

                        if isinstance(handler, handler_type):
                            try:
                                if await handler.check(self.client, parsed_update):
                                    args = (parsed_update,)
                            except Exception as e:
                                log.exception(e)
                                continue

                        elif isinstance(handler, RawUpdateHandler):
                            try:
                                if await handler.check(self.client, update):
                                    args = (update, users, chats)
                            except Exception as e:
                                log.exception(e)
                                continue

                        if args is None:
                            continue

                        try:
                            if inspect.iscoroutinefunction(handler.callback):
                                await handler.callback(self.client, *args)
                            else:
                                await asyncio.get_running_loop().run_in_executor(
                                    self.client.executor,
                                    handler.callback,
                                    self.client,
                                    *args,
                                )
                        except pyrogram.StopPropagation:
                            raise
                        except pyrogram.ContinuePropagation:
                            continue
                        except Exception as exc:
                            await self.handle_update_handler_exception(
                                exc,
                                handler,
                                update,
                                users,
                                chats,
                            )

                        break
            except pyrogram.StopPropagation:
                pass
            except Exception as e:
                log.exception(e)

    async def handle_update_handler_exception(
        self,
        exc: Exception,
        update_handler: Handler[Any],
        update: pyrogram.raw.base.Update,
        users: dict[int, pyrogram.raw.base.User],
        chats: dict[int, pyrogram.raw.base.Chat],
    ) -> None:
        handled = False
        try:
            for group in self.groups.values():
                for handler in group:
                    if not isinstance(handler, ErrorHandler):
                        continue

                    if not isinstance(exc, handler.exceptions):
                        continue

                    try:
                        if inspect.iscoroutinefunction(handler.callback):
                            await handler.callback(
                                self.client, exc, update_handler, update, users, chats
                            )
                        else:
                            await asyncio.get_running_loop().run_in_executor(
                                self.client.executor,
                                handler.callback,
                                self.client,
                                exc,
                                update_handler,
                                update,
                                users,
                                chats,
                            )
                    except pyrogram.StopPropagation:
                        handled = True
                        raise
                    except pyrogram.ContinuePropagation:
                        handled = True
                        continue
                    except Exception:
                        log.exception("Error handler raised an exception:")
                    else:
                        handled = True

                    break
        except pyrogram.StopPropagation:
            pass
        finally:
            if not handled:
                log.error(
                    f"Unexpected exception raised in {type(update_handler).__name__}:",
                    exc_info=(type(exc), exc, exc.__traceback__),
                )
