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

import contextlib
import logging
from functools import partial
from itertools import groupby
from typing import TYPE_CHECKING, BinaryIO, Literal, SupportsIndex, overload

import pyrogram
from pyrogram import enums, raw, types, utils
from pyrogram.errors import (
    ChannelForumMissing,
    ChannelInvalid,
    ChannelPrivate,
    ChatAdminRequired,
    MessageIdsEmpty,
    PeerIdInvalid,
)
from pyrogram.parser import Parser

from ..object import Object
from ..update import Update

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import datetime, timedelta
    from io import BytesIO
    from re import Match

    from pyrogram._typing import PathType
    from pyrogram.types.messages_and_media.forum_topic_created import ForumTopicCreated

log = logging.getLogger(__name__)


class Str(str):
    """A message text or caption, indexed the way Telegram counts it.

    Entity offsets and lengths are counted in UTF-16 units, so indexing and slicing count
    them too: ``text[entity.offset:entity.offset + entity.length]`` is that entity's text.
    An emoji, and any other code point outside the Basic Multilingual Plane, takes two of
    those units, and a cut falling between them widens outward to the whole code point, so
    a slice can come back one code point longer at either end than it asked for. Half a
    code point is never returned.
    """

    __slots__ = ("entities",)

    def __init__(self, *args):
        super().__init__()

        self.entities: list[types.MessageEntity] | None = None

    def init(self, entities: list):
        self.entities = entities

        return self

    @property
    def markdown(self) -> str:
        return Parser.unparse(self, self.entities, False)

    @property
    def html(self) -> str:
        return Parser.unparse(self, self.entities, True)

    def __getitem__(self, item: SupportsIndex | slice) -> str:
        text = str(self)

        # Telegram counts offsets in UTF-16 units, where a code point above `0xFFFF` takes
        #  two, so "😀 250" is 6 offsets long over 5 characters. This table says which
        #  character each offset lands in: [0, 0, 1, 2, 3, 4]. The emoji owns offsets 0 and
        #  1, so an index or a cut between the two still names the whole emoji.
        character_index_at_offset: list[int] = []
        for character_index, character in enumerate(text):
            utf_16_units = 2 if ord(character) > 0xFFFF else 1
            character_index_at_offset += [character_index] * utf_16_units

        if not isinstance(item, slice):
            return text[character_index_at_offset[item]]

        # A slice spanning both offsets of the emoji names its character twice, and
        #  `groupby` drops the repeat.
        selected = character_index_at_offset[item]

        return "".join(text[character_index] for character_index, _ in groupby(selected))


class Message(Object, Update):
    """A message.

    Parameters:
        id (``int``):
            Unique message identifier inside this chat, 0 for ephemeral messages.
            In specific instances (e.g., a message containing a video sent to a big chat), the server might automatically schedule a message instead of sending it immediately.
            In such cases, this message will be unusable until it is actually sent.

        from_user (:obj:`~pyrogram.types.User`, *optional*):
            Sender, empty for messages sent to channels.

        sender_chat (:obj:`~pyrogram.types.Chat`, *optional*):
            Sender of the message, sent on behalf of a chat.
            The channel itself for channel messages.
            The supergroup itself for messages from anonymous group administrators.
            The linked channel for messages automatically forwarded to the discussion group.

        sender_boost_count (``int``, *optional*):
            If the sender of the message boosted the chat, the number of boosts added by the user.

        sender_business_bot (:obj:`~pyrogram.types.User`, *optional*):
            The bot that actually sent the message on behalf of the business account. Available only for outgoing messages sent on behalf of the connected business account.

        sender_tag (``str``, *optional*):
            Tag or custom title of the sender of the message.
            For supergroups only.

        receiver_user (:obj:`~pyrogram.types.User`, *optional*):
            For ephemeral messages, the user who received the message.

        ephemeral_message_id (``int``, *optional*):
            For ephemeral messages, identifier of the ephemeral message inside this chat.
            The identifier may be reused for another ephemeral message after the message is deleted or expires.

        date (:py:obj:`~datetime.datetime`, *optional*):
            Date the message was sent.

        guest_query_id (``str``, *optional*):
            The unique identifier for the guest query.
            Use this identifier with the method :meth:`~pyrogram.Client.answer_guest_query` to send a response message.
            If non-empty, the message belongs to the chat where the guest bot was summoned, which may not coincide with other existing bot chats sharing the same identifier.

        chat (:obj:`~pyrogram.types.Chat`, *optional*):
            Conversation the message belongs to.

        topic_message (``bool``, *optional*):
            True, if the message is a forum topic message.

        automatic_forward (``bool``, *optional*):
            True, if the message is a channel post that was automatically forwarded to the connected discussion group.

        from_offline (``bool``, *optional*):
            True, if the message was sent by an implicit action, for example, as an away or a greeting business message, or as a scheduled message.

        topic (:obj:`~pyrogram.types.ForumTopic` | :obj:`~pyrogram.types.DirectMessagesTopic`, *optional*):
            Topic the message belongs to.
            A :obj:`~pyrogram.types.ForumTopic` in a forum, a :obj:`~pyrogram.types.DirectMessagesTopic` in a channel
            direct messages chat.

        forward_origin (:obj:`~pyrogram.types.MessageOrigin`, *optional*):
            Information about the original message for forwarded messages.

        message_thread_id (``int``, *optional*):
            Unique identifier of a message thread to which the message belongs.
            For forums only.

        direct_messages_topic_id (``int``, *optional*):
            Unique identifier of a topic in a channel direct messages chat administered by the current user.
            For direct chats only.

        effect_id (``int``, *optional*):
            Unique identifier of the message effect.
            For private chats only.

        rich_message (:obj:`~pyrogram.types.Message`, *optional*):
            Message is a rich formatted message.

        reply_to_message_id (``int``, *optional*):
            The id of the message which this message directly replied to.

        reply_to_story_id (``int``, *optional*):
            The id of the story which this message directly replied to.

        reply_to_story_user_id (``int``, *optional*):
            The id of the story sender which this message directly replied to.

        reply_to_top_message_id (``int``, *optional*):
            The id of the first message which started this message thread.

        reply_to_poll_option_id (``str``, *optional*):
            Persistent identifier of the specific poll option that is being replied to.

        reply_to_message (:obj:`~pyrogram.types.Message`, *optional*):
            For replies, the original message. Note that the Message object in this field will not contain
            further reply_to_message fields even if it itself is a reply.

        reply_to_story (:obj:`~pyrogram.types.Story`, *optional*):
            For replies, the original story.

        reply_to_checklist_task_id (``int``, *optional*):
            Identifier of the specific checklist task that is being replied to.

        mentioned (``bool``, *optional*):
            The message contains a mention.

        empty (``bool``, *optional*):
            The message is empty.
            A message can be empty in case it was deleted or you tried to retrieve a message that doesn't exist yet.

        service (:obj:`~pyrogram.enums.MessageServiceType`, *optional*):
            The message is a service message.
            This field will contain the enumeration type of the service message.
            You can use ``service = getattr(message, message.service.value)`` to access the service message.

        media (:obj:`~pyrogram.enums.MessageMediaType`, *optional*):
            The message is a media message.
            This field will contain the enumeration type of the media message.
            You can use ``media = getattr(message, message.media.value)`` to access the media message.

        paid_media (:obj:`~pyrogram.types.PaidMediaInfo`, *optional*):
            The message is a paid media message.

        checklist (:obj:`~pyrogram.types.Checklist`, *optional*):
            The message is a checklist message.

        show_caption_above_media (``bool``, *optional*):
            If True, caption must be shown above the message media.

        edit_date (:py:obj:`~datetime.datetime`, *optional*):
            Date the message was last edited.

        edit_hidden (``bool``, *optional*):
            The message shown as not modified.
            A message can be not modified in case it has received a reaction.

        media_group_id (``int``, *optional*):
            The unique identifier of a media message group this message belongs to.

        author_signature (``str``, *optional*):
            Signature of the post author for messages in channels, or the custom title of an anonymous group
            administrator.

        is_paid_post (``bool``, *optional*):
            True, if the message is a paid post.
            Note that such posts must not be deleted for 24 hours to receive the payment and can't be edited.

        has_protected_content (``bool``, *optional*):
            True, if the message can't be forwarded.

        has_media_spoiler (``bool``, *optional*):
            True, if the message media is covered by a spoiler animation.

        text (``str``, *optional*):
            For text messages, the actual UTF-8 text of the message, 0-4096 characters.
            If the message contains entities (bold, italic, ...) you can access *text.markdown* or
            *text.html* to get the marked up message text. In case there is no entity, the fields
            will contain the same text as *text*.

        entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
            For text messages, special entities like usernames, URLs, bot commands, etc. that appear in the text.

        caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
            For messages with a caption, special entities like usernames, URLs, bot commands, etc. that appear
            in the caption.

        audio (:obj:`~pyrogram.types.Audio`, *optional*):
            Message is an audio file, information about the file.

        document (:obj:`~pyrogram.types.Document`, *optional*):
            Message is a general file, information about the file.

        photo (:obj:`~pyrogram.types.Photo`, *optional*):
            Message is a photo, information about the photo.

        live_photo (:obj:`~pyrogram.types.LivePhoto`, *optional*):
            Message is a live photo, information about the live photo.
            For backward compatibility, when this field is set, the photo field will also be set.

        sticker (:obj:`~pyrogram.types.Sticker`, *optional*):
            Message is a sticker, information about the sticker.

        animation (:obj:`~pyrogram.types.Animation`, *optional*):
            Message is an animation, information about the animation.

        game (:obj:`~pyrogram.types.Game`, *optional*):
            Message is a game, information about the game.

        giveaway (:obj:`~pyrogram.types.Giveaway`, *optional*):
            Message is a giveaway, information about the giveaway.

        invoice (:obj:`~pyrogram.types.Invoice`, *optional*):
            Message is a invoice, information about the invoice.
            `More about payments » <https://core.telegram.org/bots/api#payments>`_

        story (:obj:`~pyrogram.types.Story`, *optional*):
            Message is a story, information about the story.

        video (:obj:`~pyrogram.types.Video`, *optional*):
            Message is a video, information about the video.

        video_processing_pending (``bool``, *optional*):
            True, if the video is still processing.

        voice (:obj:`~pyrogram.types.Voice`, *optional*):
            Message is a voice message, information about the file.

        video_note (:obj:`~pyrogram.types.VideoNote`, *optional*):
            Message is a video note, information about the video message.

        widget (:obj:`~pyrogram.types.Widget`, *optional*):
            Message is an HTML widget, information about the widget.

        caption (``str``, *optional*):
            Caption for the audio, document, photo, video or voice, 0-1024 characters.
            If the message contains caption entities (bold, italic, ...) you can access *caption.markdown* or
            *caption.html* to get the marked up caption text. In case there is no caption entity, the fields
            will contain the same text as *caption*.

        contact (:obj:`~pyrogram.types.Contact`, *optional*):
            Message is a shared contact, information about the contact.

        location (:obj:`~pyrogram.types.Location`, *optional*):
            Message is a shared location, information about the location.

        venue (:obj:`~pyrogram.types.Venue`, *optional*):
            Message is a venue, information about the venue.

        web_page (:obj:`~pyrogram.types.WebPage`, *optional*):
            Message was sent with a webpage preview.

        link_preview_options (:obj:`~pyrogram.types.LinkPreviewOptions`, *optional*):
            Options used for link preview generation for the message.

        poll (:obj:`~pyrogram.types.Poll`, *optional*):
            Message is a native poll, information about the poll.

        dice (:obj:`~pyrogram.types.Dice`, *optional*):
            A dice containing a value that is randomly generated by Telegram.

        new_chat_members (List of :obj:`~pyrogram.types.User`, *optional*):
            New members that were added to the group or supergroup and information about them
            (the bot itself may be one of these members).

        left_chat_member (:obj:`~pyrogram.types.User`, *optional*):
            A member was removed from the group, information about them (this member may be the bot itself).

        chat_owner_left (:obj:`~pyrogram.types.ChatOwnerLeft`, *optional*):
            Service message: chat owner has left.

        chat_owner_changed (:obj:`~pyrogram.types.ChatOwnerChanged`, *optional*):
            Service message: chat owner has changed.

        chat_join_type (:obj:`~pyrogram.enums.ChatJoinType`, *optional*):
            This field will contain the enumeration type of how the user had joined the chat.

        new_chat_title (``str``, *optional*):
            A chat title was changed to this value.

        new_chat_photo (:obj:`~pyrogram.types.Photo`, *optional*):
            A chat photo was change to this value.

        delete_chat_photo (``bool``, *optional*):
            Service message: the chat photo was deleted.

        group_chat_created (``bool``, *optional*):
            Service message: the group has been created.

        supergroup_chat_created (``bool``, *optional*):
            Service message: the supergroup has been created.
            This field can't be received in a message coming through updates, because bot can't be a member of a
            supergroup when it is created. It can only be found in reply_to_message if someone replies to a very
            first message in a directly created supergroup.

        channel_chat_created (``bool``, *optional*):
            Service message: the channel has been created.
            This field can't be received in a message coming through updates, because bot can't be a member of a
            channel when it is created. It can only be found in reply_to_message if someone replies to a very
            first message in a channel.

        migrate_to_chat_id (``int``, *optional*):
            The group has been migrated to a supergroup with the specified identifier.
            This number may be greater than 32 bits and some programming languages may have difficulty/silent defects
            in interpreting it. But it is smaller than 52 bits, so a signed 64 bit integer or double-precision float
            type are safe for storing this identifier.

        migrate_from_chat_id (``int``, *optional*):
            The supergroup has been migrated from a group with the specified identifier.
            This number may be greater than 32 bits and some programming languages may have difficulty/silent defects
            in interpreting it. But it is smaller than 52 bits, so a signed 64 bit integer or double-precision float
            type are safe for storing this identifier.

        pinned_message (:obj:`~pyrogram.types.Message`, *optional*):
            Specified message was pinned.
            Note that the Message object in this field will not contain further reply_to_message fields even if it
            is itself a reply.

        game_high_score (:obj:`~pyrogram.types.GameHighScore`, *optional*):
            The game score for a user.
            The reply_to_message field will contain the game Message.

        views (``int``, *optional*):
            Channel post views.

        forwards (``int``, *optional*):
            Channel post forwards.

        via_bot (:obj:`~pyrogram.types.User`):
            The information of the bot that generated the message from an inline query of a user.

        outgoing (``bool``, *optional*):
            Whether the message is incoming or outgoing.
            Messages received from other chats are incoming (*outgoing* is False).
            Messages sent from yourself to other chats are outgoing (*outgoing* is True).
            An exception is made for your own personal chat; messages sent there will be incoming.

        external_reply (:obj:`~pyrogram.types.ExternalReplyInfo`, *optional*):
            Information about the message that is being replied to, which may come from another chat or forum topic.

        quote (:obj:`~pyrogram.types.TextQuote`, *optional*):
            Chosen quote from the replied message.

        matches (List of regex Matches, *optional*):
            A list containing all `Match Objects <https://docs.python.org/3/library/re.html#match-objects>`_ that match
            the text of this message. Only applicable when using :obj:`filters.regex <pyrogram.filters.regex>`.

        command (List of ``str``, *optional*):
            A list containing the command and its arguments, if any.
            E.g.: "/start 1 2 3" would produce ["start", "1", "2", "3"].
            Only applicable when using :obj:`~pyrogram.filters.command`.

        forum_topic_created (:obj:`~pyrogram.types.ForumTopicCreated`, *optional*):
            Service message: forum topic created

        forum_topic_closed (:obj:`~pyrogram.types.ForumTopicClosed`, *optional*):
            Service message: forum topic closed

        forum_topic_reopened (:obj:`~pyrogram.types.ForumTopicReopened`, *optional*):
            Service message: forum topic reopened

        forum_topic_edited (:obj:`~pyrogram.types.ForumTopicEdited`, *optional*):
            Service message: forum topic edited

        general_forum_topic_hidden (:obj:`~pyrogram.types.GeneralForumTopicHidden`, *optional*):
            Service message: general forum topic hidden

        general_forum_topic_unhidden (:obj:`~pyrogram.types.GeneralForumTopicUnhidden`, *optional*):
            Service message: general forum topic unhidden

        video_chat_scheduled (:obj:`~pyrogram.types.VideoChatScheduled`, *optional*):
            Service message: voice chat scheduled.

        history_cleared (:obj:`~pyrogram.types.HistoryCleared`, *optional*):
            Service message: history cleared

        video_chat_started (:obj:`~pyrogram.types.VideoChatStarted`, *optional*):
            Service message: the voice chat started.

        video_chat_ended (:obj:`~pyrogram.types.VideoChatEnded`, *optional*):
            Service message: the voice chat has ended.

        video_chat_members_invited (:obj:`~pyrogram.types.VideoChatMembersInvited`, *optional*):
            Service message: new members were invited to the voice chat.

        phone_call_started (:obj:`~pyrogram.types.PhoneCallStarted`, *optional*):
            Service message: phone call started.

        phone_call_ended (:obj:`~pyrogram.types.PhoneCallEnded`, *optional*):
            Service message: phone call ended.

        web_app_data (:obj:`~pyrogram.types.WebAppData`, *optional*):
            Service message: web app data sent to the bot.

        paid_messages_refunded (:obj:`~pyrogram.types.PaidMessagesRefunded`, *optional*):
            Service message: paid messages refunded.

        paid_messages_price_changed (:obj:`~pyrogram.types.PaidMessagesPriceChanged`, *optional*):
            Service message: paid messages price.

        direct_message_price_changed (:obj:`~pyrogram.types.DirectMessagePriceChanged`, *optional*):
            Service message: direct messages price.

        checklist_tasks_done (:obj:`~pyrogram.types.ChecklistTasksDone`, *optional*):
            Service message: checklist tasks done.

        checklist_tasks_added (:obj:`~pyrogram.types.ChecklistTasksAdded`, *optional*):
            Service message: checklist tasks added.

        community_chat_added (:obj:`~pyrogram.types.CommunityChatAdded`, *optional*):
            Service message: chat added to a :obj:`~pyrogram.types.Community`.

        community_chat_removed (:obj:`~pyrogram.types.CommunityChatRemoved`, *optional*):
            Service message: chat removed from a :obj:`~pyrogram.types.Community`.

        community_chat_joined (:obj:`~pyrogram.types.CommunityChatJoined`, *optional*):
            Service message: chat was joined by a user from a :obj:`~pyrogram.types.Community`.

        ton_wallet_transfer (:obj:`~pyrogram.types.TonWalletTransfer`, *optional*):
            Service message: a transfer with a TON wallet.

        ton_connect_request (:obj:`~pyrogram.types.TonConnectRequest`, *optional*):
            Service message: a request from a dApp was received through TON Connect.

        paid_messages_waived (:obj:`~pyrogram.types.PaidMessagesWaived`, *optional*):
            Service message: the sender of the message used a link of the other user, which allows sending messages to the user without paying Telegram Stars.

        premium_gift_code (:obj:`~pyrogram.types.PremiumGiftCode`, *optional*):
            Service message: premium gift code information.

        gifted_premium (:obj:`~pyrogram.types.GiftedPremium`, *optional*):
            Service message: gifted premium information.

        gifted_stars (:obj:`~pyrogram.types.GiftedStars`, *optional*):
            Service message: gifted stars information.

        gifted_grams (:obj:`~pyrogram.types.GiftedGrams`, *optional*):
            Service message: gifted TON Grams information.

        gift (:obj:`~pyrogram.types.Gift`, *optional*):
            Service message: star gift information.

        is_prepaid_upgrade (``bool``, *optional*):
            True, if the messages is about prepaid upgrade of the gift by another user.

        is_from_auction (``bool``, *optional*):
            True, if the message is a notification about a gift won on an auction.

        suggest_profile_photo (:obj:`~pyrogram.types.Photo`, *optional*):
            Service message: suggested profile photo.

        suggest_birthday (:obj:`~pyrogram.types.Birthday`, *optional*):
            Service message: suggested birthday.

        users_shared (:obj:`~pyrogram.types.UsersShared`, *optional*):
            Service message: users shared information.

        chat_shared (:obj:`~pyrogram.types.ChatShared`, *optional*):
            Service message: chat shared information.

        successful_payment (:obj:`~pyrogram.types.SuccessfulPayment`, *optional*):
            Service message: successful payment.

        refunded_payment (:obj:`~pyrogram.types.RefundedPayment`, *optional*):
            Service message: refunded payment.

        suggested_post_approval_failed (:obj:`~pyrogram.types.SuggestedPostApprovalFailed`, *optional*):
            Service message: suggested post approval failed.

        suggested_post_approved (:obj:`~pyrogram.types.SuggestedPostApproved`, *optional*):
            Service message: suggested post approved.

        suggested_post_declined (:obj:`~pyrogram.types.SuggestedPostDeclined`, *optional*):
            Service message: suggested post declined.

        suggested_post_paid (:obj:`~pyrogram.types.SuggestedPostPaid`, *optional*):
            Service message: suggested post paid.

        suggested_post_refunded (:obj:`~pyrogram.types.SuggestedPostRefunded`, *optional*):
            Service message: suggested post refunded.

        giveaway_created (``bool``, *optional*):
            Service message: giveaway launched.

        giveaway_winners (:obj:`~pyrogram.types.GiveawayWinners`, *optional*):
            A giveaway with public winners was completed.

        giveaway_completed (:obj:`~pyrogram.types.GiveawayCompleted`, *optional*):
            Service message: a giveaway without public winners was completed.

        managed_bot_created (:obj:`~pyrogram.types.ManagedBotCreated`, *optional*):
            Service message: user created a bot that will be managed by the current bot.

        poll_option_added (:obj:`~pyrogram.types.PollOptionAdded`, *optional*):
            Service message: answer option was added to a poll.

        poll_option_deleted (:obj:`~pyrogram.types.PollOptionDeleted`, *optional*):
            Service message: answer option was deleted from a poll.

        chat_set_theme (:obj:`~pyrogram.types.ChatTheme`, *optional*):
            Service message: The chat theme was changed.

        chat_set_background (:obj:`~pyrogram.types.ChatBackground`, *optional*):
            Service message: The chat background was changed.

        set_message_auto_delete_time (``int``, *optional*):
            Service message: The auto-delete or self-destruct timer for messages in the chat has been changed.

        chat_boost (``int``, *optional*):
            Service message: The chat was boosted by the sender of the message.
            Number of times the chat was boosted.

        write_access_allowed (:obj:`~pyrogram.types.WriteAccessAllowed`, *optional*):
            Service message: the user allowed the bot to write messages after adding it to the attachment or side menu, launching a Web App from a link, or accepting an explicit request from a Web App sent by the method `requestWriteAccess <https://core.telegram.org/bots/webapps#initializing-mini-apps>`__

        connected_website (``str``, *optional*):
            The domain name of the website on which the user has logged in. `More about Telegram Login <https://core.telegram.org/widgets/login>`__

        contact_registered (:obj:`~pyrogram.types.ContactRegistered`, *optional*):
            Service message: Contact registered in Telegram.

        proximity_alert_triggered (:obj:`~pyrogram.types.ProximityAlertTriggered`, *optional*):
            Service message: A user in the chat came within proximity alert range.

        giveaway_prize_stars (:obj:`~pyrogram.types.GiveawayPrizeStars`, *optional*):
            Service message: Stars were received by the current user from a giveaway.

        screenshot_taken (:obj:`~pyrogram.types.ScreenshotTaken`, *optional*):
            Service message: screenshot of a message in the chat has been taken.

        upgraded_gift_purchase_offer (:obj:`~pyrogram.types.UpgradedGiftPurchaseOffer`, *optional*):
            Service message: An offer to purchase an upgraded gift was sent or received.

        upgraded_gift_purchase_offer_rejected (:obj:`~pyrogram.types.UpgradedGiftPurchaseOfferRejected`, *optional*):
            Service message: An offer to purchase a gift was rejected or expired.

        chat_has_protected_content_toggled (:obj:`~pyrogram.types.ChatHasProtectedContentToggled`, *optional*):
            Service message: An ``has_protected_content`` setting was changed or request to change it was rejected in a chat.

        chat_has_protected_content_disable_requested (:obj:`~pyrogram.types.ChatHasProtectedContentDisableRequested`, *optional*):
            Service message: An process requested to disable ``has_protected_content`` in a chat.

        business_connection_id (``str``, *optional*):
            Unique identifier of the business connection from which the message was received.
            If non-empty, the message belongs to a chat of the corresponding business account that is independent from any potential bot chat which might share the same identifier.
            This update may at times be triggered by unavailable changes to message fields that are either unavailable or not actively used by the current bot.

        reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
            Additional interface options. An object for an inline keyboard, custom reply keyboard,
            instructions to remove reply keyboard or to force a reply from the user.

        reactions (:obj:`~pyrogram.types.MessageReactions`):
            Reactions of this message.

        send_paid_messages_stars (``int``, *optional*):
            The number of Telegram Stars the sender paid to send the message.

        unread_media (``bool``, *optional*):
            True, if there are unread media attachments in this message.

        silent (``bool``, *optional*):
            True, if the message sent without notification.

        legacy (``bool``, *optional*):
            True, if the message is a legacy message.
            This means that the message is based on the old layer and should be refetched with the new layer.

        pinned (``bool``, *optional*):
            True, if the message is pinned.

        restriction_reason (List of :obj:`~pyrogram.types.RestrictionReason`, *optional*):
            Contains a list of human-readable description of the reason why access to this message must be restricted.

        fact_check (:obj:`~pyrogram.types.FactCheck`, *optional*):
            Information about fact-check added to the message.

        suggested_post_info (:obj:`~pyrogram.types.SuggestedPostInfo`, *optional*):
            Information about the suggested post.

        channel_post (``bool``, *optional*):
            True, if the message is a channel post.

        repeat_period (``int``, *optional*):
            Period after which the message will be sent again in seconds.

        summary_language_code (``str``, *optional*):
            IETF language tag of the message language on which it can be summarized.
            None if summary isn't available for the message.

        guest_bot_caller_user (:obj:`~pyrogram.types.User`, *optional*):
            For a message sent by a guest bot, this is the user whose original message triggered the bot's response.

        guest_bot_caller_chat (:obj:`~pyrogram.types.Chat`, *optional*):
            For a message sent by a guest bot, this is the chat whose original message triggered the bot's response.

        raw (:obj:`~pyrogram.raw.types.Message`, *optional*):
            The raw message object, as received from the Telegram API.

        link (``str``, *property*):
            Generate a link to this message in groups and channels.
            In private chats with a bot, return a link to the topic if available.
            Such a link opens the topic only for the user in whose private chat it exists.

        content (``str``, *property*):
            The text or caption content of the message.
    """

    # TODO: replace media params to MessageContent class
    def __init__(
        self,
        *,
        client: pyrogram.Client | None = None,
        id: int,
        from_user: types.User | None = None,
        sender_chat: types.Chat | None = None,
        sender_boost_count: int | None = None,
        sender_business_bot: types.User | None = None,
        sender_tag: str | None = None,
        receiver_user: types.User | None = None,
        ephemeral_message_id: int | None = None,
        date: datetime | None = None,
        guest_query_id: str | None = None,
        chat: types.Chat | None = None,
        topic_message: bool | None = None,
        automatic_forward: bool | None = None,
        from_offline: bool | None = None,
        show_caption_above_media: bool | None = None,
        external_reply: types.ExternalReplyInfo | None = None,
        quote: types.TextQuote | None = None,
        topic: types.ForumTopic | types.DirectMessagesTopic | None = None,
        forward_origin: types.MessageOrigin | None = None,
        message_thread_id: int | None = None,
        direct_messages_topic_id: int | None = None,
        effect_id: int | None = None,
        rich_message: types.RichMessage | None = None,
        reply_to_message_id: int | None = None,
        reply_to_story_id: int | None = None,
        reply_to_story_user_id: int | None = None,
        reply_to_top_message_id: int | None = None,
        reply_to_poll_option_id: str | None = None,
        reply_to_message: Message | None = None,
        reply_to_story: types.Story | None = None,
        reply_to_checklist_task_id: int | None = None,
        mentioned: bool | None = None,
        empty: bool | None = None,
        service: enums.MessageServiceType | None = None,
        scheduled: bool | None = None,
        from_scheduled: bool | None = None,
        media: enums.MessageMediaType | None = None,
        paid_media: types.PaidMediaInfo | None = None,
        checklist: types.Checklist | None = None,
        edit_date: datetime | None = None,
        edit_hidden: bool | None = None,
        media_group_id: int | None = None,
        author_signature: str | None = None,
        is_paid_post: bool | None = None,
        has_protected_content: bool | None = None,
        has_media_spoiler: bool | None = None,
        text: Str | None = None,
        entities: list[types.MessageEntity] | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        audio: types.Audio | None = None,
        document: types.Document | None = None,
        photo: types.Photo | None = None,
        live_photo: types.LivePhoto | None = None,
        sticker: types.Sticker | None = None,
        animation: types.Animation | None = None,
        game: types.Game | None = None,
        giveaway: types.Giveaway | None = None,
        giveaway_winners: types.GiveawayWinners | None = None,
        giveaway_completed: types.GiveawayCompleted | None = None,
        managed_bot_created: types.ManagedBotCreated | None = None,
        poll_option_added: types.PollOptionAdded | None = None,
        poll_option_deleted: types.PollOptionDeleted | None = None,
        invoice: types.Invoice | None = None,
        story: types.Story | None = None,
        video: types.Video | None = None,
        video_processing_pending: bool | None = None,
        voice: types.Voice | None = None,
        widget: types.Widget | None = None,
        video_note: types.VideoNote | None = None,
        caption: Str | None = None,
        contact: types.Contact | None = None,
        location: types.Location | None = None,
        venue: types.Venue | None = None,
        web_page: types.WebPage | None = None,
        link_preview_options: types.LinkPreviewOptions | None = None,
        poll: types.Poll | None = None,
        dice: types.Dice | None = None,
        new_chat_members: list[types.User] | None = None,
        left_chat_member: types.User | None = None,
        chat_owner_left: types.ChatOwnerLeft | None = None,
        chat_owner_changed: types.ChatOwnerChanged | None = None,
        chat_join_type: enums.ChatJoinType | None = None,
        new_chat_title: str | None = None,
        new_chat_photo: types.Photo | None = None,
        delete_chat_photo: bool | None = None,
        group_chat_created: bool | None = None,
        supergroup_chat_created: bool | None = None,
        channel_chat_created: bool | None = None,
        migrate_to_chat_id: int | None = None,
        migrate_from_chat_id: int | None = None,
        pinned_message: Message | None = None,
        game_high_score: types.GameHighScore | None = None,
        views: int | None = None,
        forwards: int | None = None,
        via_bot: types.User | None = None,
        outgoing: bool | None = None,
        matches: list[Match] | None = None,
        command: list[str] | None = None,
        forum_topic_created: types.ForumTopicCreated | None = None,
        forum_topic_closed: types.ForumTopicClosed | None = None,
        forum_topic_reopened: types.ForumTopicReopened | None = None,
        forum_topic_edited: types.ForumTopicEdited | None = None,
        general_forum_topic_hidden: types.GeneralForumTopicHidden | None = None,
        general_forum_topic_unhidden: types.GeneralForumTopicUnhidden | None = None,
        video_chat_scheduled: types.VideoChatScheduled | None = None,
        history_cleared: types.HistoryCleared | None = None,
        video_chat_started: types.VideoChatStarted | None = None,
        video_chat_ended: types.VideoChatEnded | None = None,
        video_chat_members_invited: types.VideoChatMembersInvited | None = None,
        phone_call_started: types.PhoneCallStarted | None = None,
        phone_call_ended: types.PhoneCallEnded | None = None,
        web_app_data: types.WebAppData | None = None,
        paid_messages_refunded: types.PaidMessagesRefunded | None = None,
        paid_messages_price_changed: types.PaidMessagesPriceChanged | None = None,
        direct_message_price_changed: types.DirectMessagePriceChanged | None = None,
        checklist_tasks_done: list[types.ChecklistTasksDone] | None = None,
        checklist_tasks_added: list[types.ChecklistTasksAdded] | None = None,
        community_chat_added: types.CommunityChatAdded | None = None,
        community_chat_removed: types.CommunityChatRemoved | None = None,
        community_chat_joined: types.CommunityChatJoined | None = None,
        ton_wallet_transfer: types.TonWalletTransfer | None = None,
        ton_connect_request: types.TonConnectRequest | None = None,
        paid_messages_waived: types.PaidMessagesWaived | None = None,
        premium_gift_code: types.PremiumGiftCode | None = None,
        gifted_premium: types.GiftedPremium | None = None,
        gifted_stars: types.GiftedStars | None = None,
        gifted_grams: types.GiftedGrams | None = None,
        gift: types.Gift | None = None,
        is_prepaid_upgrade: bool | None = None,
        is_from_auction: bool | None = None,
        suggest_profile_photo: types.Photo | None = None,
        suggest_birthday: types.Birthday | None = None,
        users_shared: types.UsersShared | None = None,
        chat_shared: types.ChatShared | None = None,
        successful_payment: types.SuccessfulPayment | None = None,
        refunded_payment: types.RefundedPayment | None = None,
        suggested_post_approval_failed: types.SuggestedPostApprovalFailed | None = None,
        suggested_post_approved: types.SuggestedPostApproved | None = None,
        suggested_post_declined: types.SuggestedPostDeclined | None = None,
        suggested_post_paid: types.SuggestedPostPaid | None = None,
        suggested_post_refunded: types.SuggestedPostRefunded | None = None,
        giveaway_created: bool | None = None,
        chat_set_theme: types.ChatTheme | None = None,
        chat_set_background: types.ChatBackground | None = None,
        set_message_auto_delete_time: int | None = None,
        chat_boost: int | None = None,
        write_access_allowed: types.WriteAccessAllowed | None = None,
        connected_website: str | None = None,
        contact_registered: types.ContactRegistered | None = None,
        proximity_alert_triggered: types.ProximityAlertTriggered | None = None,
        giveaway_prize_stars: types.GiveawayPrizeStars | None = None,
        screenshot_taken: types.ScreenshotTaken | None = None,
        upgraded_gift_purchase_offer: types.UpgradedGiftPurchaseOffer | None = None,
        upgraded_gift_purchase_offer_rejected: types.UpgradedGiftPurchaseOfferRejected
        | None = None,
        chat_has_protected_content_toggled: types.ChatHasProtectedContentToggled | None = None,
        chat_has_protected_content_disable_requested: types.ChatHasProtectedContentDisableRequested
        | None = None,
        business_connection_id: str | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        reactions: types.MessageReactions | None = None,
        send_paid_messages_stars: int | None = None,
        unread_media: bool | None = None,
        silent: bool | None = None,
        legacy: bool | None = None,
        pinned: bool | None = None,
        restriction_reason: list[types.RestrictionReason] | None = None,
        fact_check: types.FactCheck | None = None,
        suggested_post_info: types.SuggestedPostInfo | None = None,
        channel_post: bool | None = None,
        repeat_period: int | None = None,
        summary_language_code: str | None = None,
        guest_bot_caller_user: types.User | None = None,
        guest_bot_caller_chat: types.Chat | None = None,
        raw: raw.types.Message | None = None,
    ):
        super().__init__(client)

        self.id = id
        self.from_user = from_user
        self.sender_chat = sender_chat
        self.sender_boost_count = sender_boost_count
        self.sender_business_bot = sender_business_bot
        self.sender_tag = sender_tag
        self.receiver_user = receiver_user
        self.ephemeral_message_id = ephemeral_message_id
        self.date = date
        self.guest_query_id = guest_query_id
        self.chat = chat
        self.topic_message = topic_message
        self.automatic_forward = automatic_forward
        self.from_offline = from_offline
        self.show_caption_above_media = show_caption_above_media
        self.external_reply = external_reply
        self.quote = quote
        self.topic = topic
        self.forward_origin = forward_origin
        self.message_thread_id = message_thread_id
        self.direct_messages_topic_id = direct_messages_topic_id
        self.effect_id = effect_id
        self.rich_message = rich_message
        self.reply_to_message_id = reply_to_message_id
        self.reply_to_story_id = reply_to_story_id
        self.reply_to_story_user_id = reply_to_story_user_id
        self.reply_to_top_message_id = reply_to_top_message_id
        self.reply_to_poll_option_id = reply_to_poll_option_id
        self.reply_to_message = reply_to_message
        self.reply_to_story = reply_to_story
        self.reply_to_checklist_task_id = reply_to_checklist_task_id
        self.mentioned = mentioned
        self.empty = empty
        self.service = service
        self.scheduled = scheduled
        self.from_scheduled = from_scheduled
        self.media = media
        self.paid_media = paid_media
        self.checklist = checklist
        self.edit_date = edit_date
        self.edit_hidden = edit_hidden
        self.media_group_id = media_group_id
        self.author_signature = author_signature
        self.is_paid_post = is_paid_post
        self.has_protected_content = has_protected_content
        self.has_media_spoiler = has_media_spoiler
        self.text = text
        self.entities = entities
        self.caption_entities = caption_entities
        self.audio = audio
        self.document = document
        self.photo = photo
        self.live_photo = live_photo
        self.sticker = sticker
        self.animation = animation
        self.game = game
        self.giveaway = giveaway
        self.giveaway_winners = giveaway_winners
        self.giveaway_completed = giveaway_completed
        self.managed_bot_created = managed_bot_created
        self.poll_option_added = poll_option_added
        self.poll_option_deleted = poll_option_deleted
        self.invoice = invoice
        self.story = story
        self.video = video
        self.video_processing_pending = video_processing_pending
        self.voice = voice
        self.widget = widget
        self.video_note = video_note
        self.caption = caption
        self.contact = contact
        self.location = location
        self.venue = venue
        self.web_page = web_page
        self.link_preview_options = link_preview_options
        self.poll = poll
        self.dice = dice
        self.new_chat_members = new_chat_members
        self.left_chat_member = left_chat_member
        self.chat_owner_left = chat_owner_left
        self.chat_owner_changed = chat_owner_changed
        self.chat_join_type = chat_join_type
        self.new_chat_title = new_chat_title
        self.new_chat_photo = new_chat_photo
        self.delete_chat_photo = delete_chat_photo
        self.group_chat_created = group_chat_created
        self.supergroup_chat_created = supergroup_chat_created
        self.channel_chat_created = channel_chat_created
        self.migrate_to_chat_id = migrate_to_chat_id
        self.migrate_from_chat_id = migrate_from_chat_id
        self.pinned_message = pinned_message
        self.game_high_score = game_high_score
        self.views = views
        self.forwards = forwards
        self.via_bot = via_bot
        self.outgoing = outgoing
        self.matches = matches
        self.command = command
        self.giveaway_prize_stars = giveaway_prize_stars
        self.screenshot_taken = screenshot_taken
        self.upgraded_gift_purchase_offer = upgraded_gift_purchase_offer
        self.upgraded_gift_purchase_offer_rejected = upgraded_gift_purchase_offer_rejected
        self.chat_has_protected_content_toggled = chat_has_protected_content_toggled
        self.chat_has_protected_content_disable_requested = (
            chat_has_protected_content_disable_requested
        )
        self.business_connection_id = business_connection_id
        self.reply_markup = reply_markup
        self.forum_topic_created = forum_topic_created
        self.forum_topic_closed = forum_topic_closed
        self.forum_topic_reopened = forum_topic_reopened
        self.forum_topic_edited = forum_topic_edited
        self.general_forum_topic_hidden = general_forum_topic_hidden
        self.general_forum_topic_unhidden = general_forum_topic_unhidden
        self.video_chat_scheduled = video_chat_scheduled
        self.history_cleared = history_cleared
        self.video_chat_started = video_chat_started
        self.video_chat_ended = video_chat_ended
        self.video_chat_members_invited = video_chat_members_invited
        self.phone_call_started = phone_call_started
        self.phone_call_ended = phone_call_ended
        self.web_app_data = web_app_data
        self.paid_messages_refunded = paid_messages_refunded
        self.paid_messages_price_changed = paid_messages_price_changed
        self.direct_message_price_changed = direct_message_price_changed
        self.checklist_tasks_done = checklist_tasks_done
        self.checklist_tasks_added = checklist_tasks_added
        self.community_chat_added = community_chat_added
        self.community_chat_removed = community_chat_removed
        self.community_chat_joined = community_chat_joined
        self.ton_wallet_transfer = ton_wallet_transfer
        self.ton_connect_request = ton_connect_request
        self.paid_messages_waived = paid_messages_waived
        self.premium_gift_code = premium_gift_code
        self.gifted_premium = gifted_premium
        self.gifted_stars = gifted_stars
        self.gifted_grams = gifted_grams
        self.gift = gift
        self.is_prepaid_upgrade = is_prepaid_upgrade
        self.is_from_auction = is_from_auction
        self.suggest_profile_photo = suggest_profile_photo
        self.suggest_birthday = suggest_birthday
        self.users_shared = users_shared
        self.chat_shared = chat_shared
        self.successful_payment = successful_payment
        self.refunded_payment = refunded_payment
        self.suggested_post_approval_failed = suggested_post_approval_failed
        self.suggested_post_approved = suggested_post_approved
        self.suggested_post_declined = suggested_post_declined
        self.suggested_post_paid = suggested_post_paid
        self.suggested_post_refunded = suggested_post_refunded
        self.giveaway_created = giveaway_created
        self.chat_set_theme = chat_set_theme
        self.chat_set_background = chat_set_background
        self.set_message_auto_delete_time = set_message_auto_delete_time
        self.chat_boost = chat_boost
        self.write_access_allowed = write_access_allowed
        self.connected_website = connected_website
        self.contact_registered = contact_registered
        self.proximity_alert_triggered = proximity_alert_triggered
        self.reactions = reactions
        self.send_paid_messages_stars = send_paid_messages_stars
        self.unread_media = unread_media
        self.silent = silent
        self.legacy = legacy
        self.pinned = pinned
        self.restriction_reason = restriction_reason
        self.fact_check = fact_check
        self.suggested_post_info = suggested_post_info
        self.channel_post = channel_post
        self.repeat_period = repeat_period
        self.summary_language_code = summary_language_code
        self.guest_bot_caller_user = guest_bot_caller_user
        self.guest_bot_caller_chat = guest_bot_caller_chat
        self.raw = raw

    @staticmethod
    async def _fetch_private_chat_users(
        client: pyrogram.Client,
        *,
        message: raw.types.Message | raw.types.MessageService | raw.types.EphemeralMessage,
        users: dict[int, raw.base.User],
    ) -> None:
        sender, peer = message.from_id, message.peer_id

        if not (isinstance(sender, raw.types.PeerUser) and isinstance(peer, raw.types.PeerUser)):
            return

        if sender.user_id in users and peer.user_id in users:
            return

        try:
            fetched = await client.invoke(
                raw.functions.users.GetUsers(
                    id=[
                        await client.resolve_peer(sender.user_id),
                        await client.resolve_peer(peer.user_id),
                    ]
                )
            )
        except PeerIdInvalid:
            return

        # `users.getUsers` answers `userEmpty` for an id with no user behind it, and
        #  the user parsers reject that, so it stays missing, as for any absent user.
        users.update(
            {user.id: user for user in fetched if isinstance(user, raw.types.User)},
        )

    @staticmethod
    async def _parse_service(
        client: pyrogram.Client,
        message: raw.types.MessageService,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
        replies: int = 1,
        business_connection_id: str | None = None,
        raw_reply_to_message: raw.base.Message | None = None,
    ) -> Message:
        from_id = utils.get_raw_peer_id(message.from_id)
        peer_id = utils.get_raw_peer_id(message.peer_id)

        await Message._fetch_private_chat_users(
            client,
            message=message,
            users=users,
        )

        # User and channel ids overlap, so the sender is a user only when its own peer says so.
        raw_sender = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=False,
        )

        from_user = (
            await types.User._parse(client, raw_sender)
            if isinstance(raw_sender, raw.types.User)
            else None
        )

        sender_chat = (
            await types.Chat._parse_chat(client, raw_sender)
            if from_user is None and raw_sender is not None
            else None
        )

        raw_chat = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=True,
        )

        chat = await types.Chat._parse_chat(client, raw_chat) if raw_chat is not None else None

        action = message.action

        connected_website = None
        write_access_allowed = None
        chat_boost = None
        supergroup_chat_created = None
        channel_chat_created = None
        migrate_from_chat_id = None
        new_chat_members = None
        chat_join_type = None
        group_chat_created = None
        delete_chat_photo = None
        left_chat_member = None
        chat_owner_left = None
        chat_owner_changed = None
        new_chat_photo = None
        new_chat_title = None
        migrate_to_chat_id = None
        contact_registered = None
        text = None
        proximity_alert_triggered = None
        premium_gift_code = None
        gifted_premium = None
        gifted_stars = None
        gifted_grams = None
        giveaway_created = None
        giveaway_completed = None
        managed_bot_created = None
        video_chat_ended = None
        video_chat_started = None
        video_chat_scheduled = None
        history_cleared = None
        video_chat_members_invited = None
        successful_payment = None
        refunded_payment = None
        suggested_post_approval_failed = None
        suggested_post_declined = None
        suggested_post_approved = None
        suggested_post_paid = None
        suggested_post_refunded = None
        phone_call_ended = None
        phone_call_started = None
        giveaway_prize_stars = None
        users_shared = None
        chat_shared = None
        screenshot_taken = None
        upgraded_gift_purchase_offer = None
        upgraded_gift_purchase_offer_rejected = None
        chat_has_protected_content_toggled = None
        chat_has_protected_content_disable_requested = None
        # passport_data_send = None
        # passport_data_received = None
        chat_set_theme = None
        chat_set_background = None
        set_message_auto_delete_time = None
        gift = None
        is_prepaid_upgrade = None
        is_from_auction = None
        suggest_profile_photo = None
        suggest_birthday = None
        forum_topic_created = None
        forum_topic_edited = None
        general_forum_topic_hidden = None
        forum_topic_closed = None
        general_forum_topic_unhidden = None
        forum_topic_reopened = None
        web_app_data = None
        paid_messages_refunded = None
        paid_messages_price_changed = None
        direct_message_price_changed = None
        checklist_tasks_done = None
        checklist_tasks_added = None
        community_chat_added = None
        community_chat_removed = None
        community_chat_joined = None
        ton_wallet_transfer = None
        ton_connect_request = None
        paid_messages_waived = None

        service_type = enums.MessageServiceType.UNSUPPORTED

        if isinstance(action, raw.types.MessageActionBotAllowed):
            if getattr(action, "domain", None):
                service_type = enums.MessageServiceType.CONNECTED_WEBSITE
                connected_website = action.domain
            else:
                service_type = enums.MessageServiceType.WRITE_ACCESS_ALLOWED
                write_access_allowed = await types.WriteAccessAllowed._parse(client, action, users)
        elif isinstance(action, raw.types.MessageActionBotInvite):
            service_type = enums.MessageServiceType.WRITE_ACCESS_ALLOWED
            write_access_allowed = await types.WriteAccessAllowed._parse(client, action, users)
        elif isinstance(action, raw.types.MessageActionBoostApply):
            service_type = enums.MessageServiceType.CHAT_BOOST
            chat_boost = action.boosts
        elif isinstance(action, raw.types.MessageActionChannelCreate):
            service_type = enums.MessageServiceType.CHANNEL_CHAT_CREATED

            if chat and chat.type == enums.ChatType.SUPERGROUP:
                supergroup_chat_created = True
                service_type = enums.MessageServiceType.SUPERGROUP_CHAT_CREATED
            else:
                channel_chat_created = True
                service_type = enums.MessageServiceType.CHANNEL_CHAT_CREATED
        elif isinstance(action, raw.types.MessageActionChannelMigrateFrom):
            service_type = enums.MessageServiceType.MIGRATE_FROM_CHAT_ID
            migrate_from_chat_id = -action.chat_id
        elif isinstance(action, raw.types.MessageActionChatAddUser):
            service_type = enums.MessageServiceType.NEW_CHAT_MEMBERS
            new_chat_members = [
                await types.User._parse(client, raw_user) if raw_user is not None else None
                for raw_user in map(users.get, action.users)
            ]
            chat_join_type = enums.ChatJoinType.BY_ADD
        elif isinstance(action, raw.types.MessageActionChatCreate):
            service_type = enums.MessageServiceType.GROUP_CHAT_CREATED
            group_chat_created = True
        elif isinstance(action, raw.types.MessageActionChatDeletePhoto):
            service_type = enums.MessageServiceType.DELETE_CHAT_PHOTO
            delete_chat_photo = True
        elif isinstance(action, raw.types.MessageActionChatDeleteUser):
            service_type = enums.MessageServiceType.LEFT_CHAT_MEMBER
            raw_left_chat_member = users.get(action.user_id)
            left_chat_member = (
                await types.User._parse(client, raw_left_chat_member)
                if raw_left_chat_member is not None
                else None
            )
        elif isinstance(action, raw.types.MessageActionNewCreatorPending):
            service_type = enums.MessageServiceType.CHAT_OWNER_LEFT
            chat_owner_left = await types.ChatOwnerLeft._parse(client, action, users)
        elif isinstance(action, raw.types.MessageActionChangeCreator):
            service_type = enums.MessageServiceType.CHAT_OWNER_CHANGED
            chat_owner_changed = await types.ChatOwnerChanged._parse(client, action, users)
        elif isinstance(action, raw.types.MessageActionChatEditPhoto):
            service_type = enums.MessageServiceType.NEW_CHAT_PHOTO
            new_chat_photo = types.Photo._parse(client, action.photo)
        elif isinstance(action, raw.types.MessageActionChatEditTitle):
            service_type = enums.MessageServiceType.NEW_CHAT_TITLE
            new_chat_title = action.title
        elif isinstance(action, raw.types.MessageActionChatJoinedByLink):
            service_type = enums.MessageServiceType.NEW_CHAT_MEMBERS
            raw_new_chat_member = users.get(utils.get_raw_peer_id(message.from_id))
            new_chat_members = [
                await types.User._parse(client, raw_new_chat_member)
                if raw_new_chat_member is not None
                else None
            ]
            chat_join_type = enums.ChatJoinType.BY_LINK
        elif isinstance(action, raw.types.MessageActionChatJoinedByRequest):
            service_type = enums.MessageServiceType.NEW_CHAT_MEMBERS
            raw_new_chat_member = users.get(utils.get_raw_peer_id(message.from_id))
            new_chat_members = [
                await types.User._parse(client, raw_new_chat_member)
                if raw_new_chat_member is not None
                else None
            ]
            chat_join_type = enums.ChatJoinType.BY_REQUEST
        elif isinstance(action, raw.types.MessageActionChatMigrateTo):
            service_type = enums.MessageServiceType.MIGRATE_TO_CHAT_ID
            migrate_to_chat_id = utils.get_channel_id(action.channel_id)
        elif isinstance(action, raw.types.MessageActionContactSignUp):
            service_type = enums.MessageServiceType.CONTACT_REGISTERED
            contact_registered = types.ContactRegistered()
        elif isinstance(action, raw.types.MessageActionCustomAction):
            service_type = enums.MessageServiceType.CUSTOM_ACTION
            text = action.message
        # TODO: elif isinstance(action, raw.types.MessageActionEmpty):
        elif isinstance(action, raw.types.MessageActionGeoProximityReached):
            service_type = enums.MessageServiceType.PROXIMITY_ALERT_TRIGGERED
            proximity_alert_triggered = await types.ProximityAlertTriggered._parse(
                client, action, users, chats
            )
        elif isinstance(action, raw.types.MessageActionGiftCode):
            service_type = enums.MessageServiceType.PREMIUM_GIFT_CODE
            premium_gift_code = await types.PremiumGiftCode._parse(client, action, users, chats)
        elif isinstance(action, raw.types.MessageActionGiftPremium):
            service_type = enums.MessageServiceType.GIFTED_PREMIUM
            gifted_premium = await types.GiftedPremium._parse(
                client,
                action,
                gifter=users.get(from_id),
                receiver=users.get(peer_id or from_id),
                users=users,
            )
        elif isinstance(action, raw.types.MessageActionGiftStars):
            service_type = enums.MessageServiceType.GIFTED_STARS
            gifted_stars = await types.GiftedStars._parse(
                client, action, gifter=users.get(from_id), receiver=users.get(peer_id or from_id)
            )
        elif isinstance(action, raw.types.MessageActionGiftTon):
            service_type = enums.MessageServiceType.GIFTED_GRAMS
            gifted_grams = await types.GiftedGrams._parse(
                client, action, gifter=users.get(from_id), receiver=users.get(peer_id or from_id)
            )
        elif isinstance(action, raw.types.MessageActionGiveawayLaunch):
            service_type = enums.MessageServiceType.GIVEAWAY_CREATED
            giveaway_created = types.GiveawayCreated._parse(client, action)
        elif isinstance(action, raw.types.MessageActionGiveawayResults):
            service_type = enums.MessageServiceType.GIVEAWAY_COMPLETED
            giveaway_completed = await types.GiveawayCompleted._parse(
                client,
                action,
                chat,
                getattr(getattr(message, "reply_to", None), "reply_to_msg_id", None),
            )
        elif isinstance(action, raw.types.MessageActionManagedBotCreated):
            service_type = enums.MessageServiceType.MANAGED_BOT_CREATED
            managed_bot_created = await types.ManagedBotCreated._parse(client, action, users)
        elif isinstance(action, raw.types.MessageActionGroupCall):
            if action.duration:
                service_type = enums.MessageServiceType.VIDEO_CHAT_ENDED
                video_chat_ended = types.VideoChatEnded._parse(action)
            else:
                service_type = enums.MessageServiceType.VIDEO_CHAT_STARTED
                video_chat_started = types.VideoChatStarted()
        elif isinstance(action, raw.types.MessageActionGroupCallScheduled):
            service_type = enums.MessageServiceType.VIDEO_CHAT_SCHEDULED
            video_chat_scheduled = types.VideoChatScheduled._parse(action)
        if isinstance(action, raw.types.MessageActionHistoryClear):
            service_type = enums.MessageServiceType.HISTORY_CLEARED
            history_cleared = types.HistoryCleared()
        elif isinstance(action, raw.types.MessageActionInviteToGroupCall):
            service_type = enums.MessageServiceType.VIDEO_CHAT_MEMBERS_INVITED
            video_chat_members_invited = await types.VideoChatMembersInvited._parse(
                client, action, users
            )
        elif isinstance(
            action, (raw.types.MessageActionPaymentSent, raw.types.MessageActionPaymentSentMe)
        ):
            service_type = enums.MessageServiceType.SUCCESSFUL_PAYMENT
            successful_payment = types.SuccessfulPayment._parse(action)
        elif isinstance(action, raw.types.MessageActionPaymentRefunded):
            service_type = enums.MessageServiceType.REFUNDED_PAYMENT
            refunded_payment = types.RefundedPayment._parse(action)
        elif isinstance(action, raw.types.MessageActionSuggestedPostApproval):
            if action.balance_too_low:
                service_type = enums.MessageServiceType.SUGGESTED_POST_APPROVAL_FAILED
                suggested_post_approval_failed = await types.SuggestedPostApprovalFailed._parse(
                    client, message
                )
            elif action.rejected:
                service_type = enums.MessageServiceType.SUGGESTED_POST_DECLINED
                suggested_post_declined = await types.SuggestedPostDeclined._parse(client, message)
            else:
                service_type = enums.MessageServiceType.SUGGESTED_POST_APPROVED
                suggested_post_approved = await types.SuggestedPostApproved._parse(client, message)
        elif isinstance(action, raw.types.MessageActionSuggestedPostSuccess):
            service_type = enums.MessageServiceType.SUGGESTED_POST_PAID
            suggested_post_paid = await types.SuggestedPostPaid._parse(client, message)
        elif isinstance(action, raw.types.MessageActionSuggestedPostRefund):
            service_type = enums.MessageServiceType.SUGGESTED_POST_REFUNDED
            suggested_post_refunded = await types.SuggestedPostRefunded._parse(client, message)
        elif isinstance(action, raw.types.MessageActionPhoneCall):
            if action.reason:
                service_type = enums.MessageServiceType.PHONE_CALL_ENDED
                phone_call_ended = types.PhoneCallEnded._parse(action)
            else:
                service_type = enums.MessageServiceType.PHONE_CALL_STARTED
                phone_call_started = types.PhoneCallStarted._parse(action)
        elif isinstance(action, raw.types.MessageActionPrizeStars):
            service_type = enums.MessageServiceType.GIVEAWAY_PRIZE_STARS
            giveaway_prize_stars = await types.GiveawayPrizeStars._parse(client, action, chats)
        elif isinstance(
            action,
            (raw.types.MessageActionRequestedPeer, raw.types.MessageActionRequestedPeerSentMe),
        ):
            if isinstance(action.peers[0], utils.PEERS_WITH_A_USER_ID):
                service_type = enums.MessageServiceType.USERS_SHARED
                users_shared = await types.UsersShared._parse(client, action, users)
            else:
                service_type = enums.MessageServiceType.CHAT_SHARED
                chat_shared = await types.ChatShared._parse(client, action, chats)
        elif isinstance(action, raw.types.MessageActionScreenshotTaken):
            service_type = enums.MessageServiceType.SCREENSHOT_TAKEN
            screenshot_taken = types.ScreenshotTaken()
        elif isinstance(action, raw.types.MessageActionStarGiftPurchaseOffer):
            service_type = enums.MessageServiceType.UPGRADED_GIFT_PURCHASE_OFFER
            upgraded_gift_purchase_offer = await types.UpgradedGiftPurchaseOffer._parse(
                client, action, users, chats
            )
        elif isinstance(action, raw.types.MessageActionStarGiftPurchaseOfferDeclined):
            service_type = enums.MessageServiceType.UPGRADED_GIFT_PURCHASE_OFFER_REJECTED
            upgraded_gift_purchase_offer_rejected = (
                await types.UpgradedGiftPurchaseOfferRejected._parse(
                    client, action, getattr(message.reply_to, "reply_to_msg_id", None), users, chats
                )
            )
        elif isinstance(action, raw.types.MessageActionNoForwardsToggle):
            service_type = enums.MessageServiceType.CHAT_HAS_PROTECTED_CONTENT_TOGGLED
            chat_has_protected_content_toggled = types.ChatHasProtectedContentToggled._parse(
                getattr(message.reply_to, "reply_to_msg_id", None), action
            )
        elif isinstance(action, raw.types.MessageActionNoForwardsRequest):
            service_type = enums.MessageServiceType.CHAT_HAS_PROTECTED_CONTENT_DISABLE_REQUESTED
            chat_has_protected_content_disable_requested = (
                types.ChatHasProtectedContentDisableRequested._parse(action)
            )
        # TODO: elif isinstance(action, raw.types.MessageActionSecureValuesSent):
        # service_type = enums.MessageServiceType.PASSPORT_DATA_SEND
        # passport_data_send = ...
        # TODO: elif isinstance(action, raw.types.MessageActionSecureValuesSentMe):
        # service_type = enums.MessageServiceType.PASSPORT_DATA_RECEIVED
        # passport_data_received = ...
        elif isinstance(action, raw.types.MessageActionSetChatTheme):
            service_type = enums.MessageServiceType.CHAT_SET_THEME
            chat_set_theme = await types.ChatTheme._parse(client, action.theme)
        elif isinstance(action, raw.types.MessageActionSetChatWallPaper):
            service_type = enums.MessageServiceType.CHAT_SET_BACKGROUND
            chat_set_background = types.ChatBackground._parse(
                client, action.wallpaper, action.same, action.for_both
            )
        elif isinstance(action, raw.types.MessageActionSetMessagesTTL):
            service_type = enums.MessageServiceType.SET_MESSAGE_AUTO_DELETE_TIME
            set_message_auto_delete_time = action.period
        elif isinstance(
            action, (raw.types.MessageActionStarGift, raw.types.MessageActionStarGiftUnique)
        ):
            service_type = enums.MessageServiceType.GIFT
            is_prepaid_upgrade = action.prepaid_upgrade
            is_from_auction = getattr(action, "auction_acquired", None)
            gift = await types.Gift._parse(client, action, users=users, chats=chats)
        elif isinstance(action, raw.types.MessageActionSuggestProfilePhoto):
            service_type = enums.MessageServiceType.SUGGEST_PROFILE_PHOTO
            suggest_profile_photo = types.Photo._parse(client, action.photo)
        elif isinstance(action, raw.types.MessageActionSuggestBirthday):
            service_type = enums.MessageServiceType.SUGGEST_BIRTHDAY
            suggest_birthday = types.Birthday._parse(action.birthday)
        elif isinstance(action, raw.types.MessageActionTopicCreate):
            service_type = enums.MessageServiceType.FORUM_TOPIC_CREATED
            forum_topic_created: ForumTopicCreated = types.ForumTopicCreated._parse(message)
        elif isinstance(action, raw.types.MessageActionTopicEdit):
            if action.hidden is True:
                service_type = enums.MessageServiceType.GENERAL_FORUM_TOPIC_HIDDEN
                general_forum_topic_hidden = types.GeneralForumTopicHidden()
            elif action.hidden is False:
                service_type = enums.MessageServiceType.GENERAL_FORUM_TOPIC_UNHIDDEN
                general_forum_topic_unhidden = types.GeneralForumTopicUnhidden()
            elif action.closed is True:
                service_type = enums.MessageServiceType.FORUM_TOPIC_CLOSED
                forum_topic_closed = types.ForumTopicClosed()
            elif action.closed is False:
                service_type = enums.MessageServiceType.FORUM_TOPIC_REOPENED
                forum_topic_reopened = types.ForumTopicReopened()
            else:
                service_type = enums.MessageServiceType.FORUM_TOPIC_EDITED
                forum_topic_edited = types.ForumTopicEdited._parse(action)
        elif isinstance(
            action,
            (raw.types.MessageActionWebViewDataSent, raw.types.MessageActionWebViewDataSentMe),
        ):
            service_type = enums.MessageServiceType.WEB_APP_DATA
            web_app_data = types.WebAppData._parse(action)
        elif isinstance(action, raw.types.MessageActionPaidMessagesRefunded):
            service_type = enums.MessageServiceType.PAID_MESSAGES_REFUNDED
            paid_messages_refunded = types.PaidMessagesRefunded._parse(action)
        elif isinstance(action, raw.types.MessageActionPaidMessagesPrice):
            if chat and chat.type == enums.ChatType.DIRECT:
                service_type = enums.MessageServiceType.DIRECT_MESSAGE_PRICE_CHANGED
                direct_message_price_changed = types.DirectMessagePriceChanged._parse(action)
            else:
                service_type = enums.MessageServiceType.PAID_MESSAGES_PRICE_CHANGED
                paid_messages_price_changed = types.PaidMessagesPriceChanged._parse(action)
        elif isinstance(action, raw.types.MessageActionTodoCompletions):
            service_type = enums.MessageServiceType.CHECKLIST_TASKS_DONE
            checklist_tasks_done = types.ChecklistTasksDone._parse(message)
        elif isinstance(action, raw.types.MessageActionTodoAppendTasks):
            service_type = enums.MessageServiceType.CHECKLIST_TASKS_ADDED
            checklist_tasks_added = await types.ChecklistTasksAdded._parse(
                client, message, users, chats
            )
        elif isinstance(action, raw.types.MessageActionChangeCommunity):
            if action.community_id:
                service_type = enums.MessageServiceType.COMMUNITY_CHAT_ADDED
                community_chat_added = await types.CommunityChatAdded._parse(client, action, chats)
            else:
                service_type = enums.MessageServiceType.COMMUNITY_CHAT_REMOVED
                community_chat_removed = types.CommunityChatRemoved()
        elif isinstance(action, raw.types.MessageActionChatJoinedViaCommunity):
            service_type = enums.MessageServiceType.COMMUNITY_CHAT_JOINED
            community_chat_joined = await types.CommunityChatJoined._parse(client, action, chats)
        elif isinstance(action, raw.types.MessageActionGramTransfer):
            service_type = enums.MessageServiceType.TON_WALLET_TRANSFER
            ton_wallet_transfer = await types.TonWalletTransfer._parse(
                client, action, from_id or peer_id, users, outgoing=message.out
            )
        elif isinstance(action, raw.types.MessageActionWalletTonConnectRequest):
            service_type = enums.MessageServiceType.TON_CONNECT_REQUEST
            ton_connect_request = await types.TonConnectRequest._parse(action)
        elif isinstance(action, raw.types.MessageActionNoPaidMessagesTokenUsed):
            service_type = enums.MessageServiceType.PAID_MESSAGES_WAIVED
            paid_messages_waived = types.PaidMessagesWaived()

        parsed_message = Message(
            id=message.id,
            date=utils.timestamp_to_datetime(message.date),
            chat=chat,
            from_user=from_user,
            sender_chat=sender_chat,
            service=service_type,
            connected_website=connected_website,
            write_access_allowed=write_access_allowed,
            chat_boost=chat_boost,
            supergroup_chat_created=supergroup_chat_created,
            channel_chat_created=channel_chat_created,
            migrate_from_chat_id=migrate_from_chat_id,
            new_chat_members=new_chat_members,
            chat_join_type=chat_join_type,
            group_chat_created=group_chat_created,
            delete_chat_photo=delete_chat_photo,
            left_chat_member=left_chat_member,
            chat_owner_left=chat_owner_left,
            chat_owner_changed=chat_owner_changed,
            new_chat_photo=new_chat_photo,
            new_chat_title=new_chat_title,
            migrate_to_chat_id=migrate_to_chat_id,
            contact_registered=contact_registered,
            text=text,
            proximity_alert_triggered=proximity_alert_triggered,
            premium_gift_code=premium_gift_code,
            gifted_premium=gifted_premium,
            gifted_stars=gifted_stars,
            gifted_grams=gifted_grams,
            giveaway_created=giveaway_created,
            giveaway_completed=giveaway_completed,
            managed_bot_created=managed_bot_created,
            video_chat_ended=video_chat_ended,
            video_chat_started=video_chat_started,
            video_chat_scheduled=video_chat_scheduled,
            history_cleared=history_cleared,
            video_chat_members_invited=video_chat_members_invited,
            successful_payment=successful_payment,
            refunded_payment=refunded_payment,
            suggested_post_approval_failed=suggested_post_approval_failed,
            suggested_post_declined=suggested_post_declined,
            suggested_post_approved=suggested_post_approved,
            suggested_post_paid=suggested_post_paid,
            suggested_post_refunded=suggested_post_refunded,
            suggest_birthday=suggest_birthday,
            phone_call_ended=phone_call_ended,
            phone_call_started=phone_call_started,
            giveaway_prize_stars=giveaway_prize_stars,
            users_shared=users_shared,
            chat_shared=chat_shared,
            screenshot_taken=screenshot_taken,
            upgraded_gift_purchase_offer=upgraded_gift_purchase_offer,
            upgraded_gift_purchase_offer_rejected=upgraded_gift_purchase_offer_rejected,
            chat_has_protected_content_toggled=chat_has_protected_content_toggled,
            chat_has_protected_content_disable_requested=chat_has_protected_content_disable_requested,
            chat_set_theme=chat_set_theme,
            chat_set_background=chat_set_background,
            set_message_auto_delete_time=set_message_auto_delete_time,
            gift=gift,
            is_prepaid_upgrade=is_prepaid_upgrade,
            is_from_auction=is_from_auction,
            suggest_profile_photo=suggest_profile_photo,
            forum_topic_created=forum_topic_created,
            forum_topic_edited=forum_topic_edited,
            general_forum_topic_hidden=general_forum_topic_hidden,
            forum_topic_closed=forum_topic_closed,
            general_forum_topic_unhidden=general_forum_topic_unhidden,
            forum_topic_reopened=forum_topic_reopened,
            web_app_data=web_app_data,
            paid_messages_refunded=paid_messages_refunded,
            paid_messages_price_changed=paid_messages_price_changed,
            direct_message_price_changed=direct_message_price_changed,
            checklist_tasks_done=checklist_tasks_done,
            checklist_tasks_added=checklist_tasks_added,
            community_chat_added=community_chat_added,
            community_chat_removed=community_chat_removed,
            community_chat_joined=community_chat_joined,
            ton_wallet_transfer=ton_wallet_transfer,
            ton_connect_request=ton_connect_request,
            paid_messages_waived=paid_messages_waived,
            reactions=await types.MessageReactions._parse(client, message.reactions, users, chats)
            if message.reactions is not None
            else None,
            business_connection_id=business_connection_id,
            raw=message,
            client=client,
        )

        if message.reply_to:
            parsed_message = await types.Message.__parse_reply(
                client=client,
                parsed_message=parsed_message,
                message=message,
                users=users,
                chats=chats,
                replies=replies,
                business_connection_id=business_connection_id,
                raw_reply_to_message=raw_reply_to_message,
            )

        if parsed_message.chat and parsed_message.chat.is_forum and not parsed_message.topic:
            parsed_topic = await client.topic_cache.get(
                (parsed_message.chat.id, parsed_message.message_thread_id)
            )

            if parsed_topic:
                parsed_message.topic = parsed_topic
            elif (
                client.fetch_topics
                and client.me
                and not client.me.is_bot
                and parsed_message.chat.id is not None
            ):
                try:
                    parsed_message.topic = await client.get_forum_topics_by_id(
                        chat_id=parsed_message.chat.id,
                        topic_ids=parsed_message.message_thread_id or 1,
                    )

                    if parsed_message.topic:
                        await client.topic_cache.set(
                            (parsed_message.chat.id, parsed_message.topic.id), parsed_message.topic
                        )
                except (ChannelPrivate, ChannelForumMissing):
                    pass

        if isinstance(action, raw.types.MessageActionGameScore):
            parsed_message.service = enums.MessageServiceType.GAME_HIGH_SCORE
            parsed_message.game_high_score = await types.GameHighScore._parse_action(
                client, message, users
            )
        elif isinstance(action, raw.types.MessageActionPinMessage):
            parsed_message.service = enums.MessageServiceType.PINNED_MESSAGE
            parsed_message.pinned_message = parsed_message.reply_to_message  # Why...
        elif isinstance(action, raw.types.MessageActionPollAppendAnswer):
            parsed_message.service = enums.MessageServiceType.POLL_OPTION_ADDED
            parsed_message.poll_option_added = await types.PollOptionAdded._parse(
                client, parsed_message.reply_to_message, action
            )
        elif isinstance(action, raw.types.MessageActionPollDeleteAnswer):
            parsed_message.service = enums.MessageServiceType.POLL_OPTION_DELETED
            parsed_message.poll_option_deleted = await types.PollOptionDeleted._parse(
                client, parsed_message.reply_to_message, action
            )

        if parsed_message.chat:
            await client.message_cache.set(
                (parsed_message.chat.id, parsed_message.id),
                parsed_message,
            )

        return parsed_message

    @staticmethod
    async def _parse_message(
        client: pyrogram.Client,
        message: raw.types.Message,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
        topics: dict[int, raw.base.ForumTopic] | None = None,
        is_scheduled: bool = False,
        replies: int = 1,
        business_connection_id: str | None = None,
        guest_query_id: str | None = None,
        raw_reply_to_message: raw.base.Message | None = None,
    ) -> Message:
        await Message._fetch_private_chat_users(
            client,
            message=message,
            users=users,
        )

        # User and channel ids overlap, so the sender is a user only when its own peer says so.
        raw_sender = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=False,
        )

        from_user = (
            await types.User._parse(client, raw_sender)
            if isinstance(raw_sender, raw.types.User)
            else None
        )

        sender_chat = (
            await types.Chat._parse_chat(client, raw_sender)
            if from_user is None and raw_sender is not None
            else None
        )

        raw_chat = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=True,
        )

        chat = await types.Chat._parse_chat(client, raw_chat) if raw_chat is not None else None

        entities = types.List(
            filter(
                lambda x: x is not None,
                [
                    await types.MessageEntity._parse(client, entity, users)
                    for entity in message.entities or []
                ],
            )
        )

        forward_header = message.fwd_from
        forward_origin = None

        if forward_header is not None and (
            forward_header.from_id or forward_header.from_name or forward_header.imported
        ):
            forward_origin = await types.MessageOrigin._parse(
                client,
                forward_header,
                users,
                chats,
            )

        photo = None
        live_photo = None
        location = None
        contact = None
        venue = None
        game = None
        giveaway = None
        giveaway_winners = None
        invoice = None
        story = None
        audio = None
        voice = None
        widget = None
        animation = None
        video = None
        video_note = None
        sticker = None
        document = None
        web_page = None
        link_preview_options = None
        poll = None
        dice = None
        paid_media = None
        checklist = None

        media = message.media
        media_type = None
        has_media_spoiler = None

        if media:
            if isinstance(media, raw.types.MessageMediaPhoto):
                if media.live_photo:
                    doc = media.video

                    if isinstance(doc, raw.types.Document):
                        attributes = {type(i): i for i in doc.attributes}

                        if raw.types.DocumentAttributeVideo in attributes:
                            video_attributes = attributes[raw.types.DocumentAttributeVideo]

                            live_photo = types.LivePhoto._parse(client, doc, video_attributes)

                    media_type = enums.MessageMediaType.LIVE_PHOTO
                else:
                    media_type = enums.MessageMediaType.PHOTO

                photo = types.Photo._parse(client, media.photo, media.ttl_seconds)
                has_media_spoiler = media.spoiler
            elif isinstance(media, raw.types.MessageMediaGeo):
                location = (
                    types.Location._parse(media.geo)
                    if isinstance(media.geo, raw.types.GeoPoint)
                    else None
                )

                media_type = enums.MessageMediaType.LOCATION
            elif isinstance(media, raw.types.MessageMediaGeoLive):
                location = types.Location._parse(media)
                media_type = enums.MessageMediaType.LOCATION
            elif isinstance(media, raw.types.MessageMediaContact):
                contact = types.Contact._parse(client, media)
                media_type = enums.MessageMediaType.CONTACT
            elif isinstance(media, raw.types.MessageMediaVenue):
                venue = types.Venue._parse(client, media)
                media_type = enums.MessageMediaType.VENUE
            elif isinstance(media, raw.types.MessageMediaGame):
                game = types.Game._parse(client, media)
                media_type = enums.MessageMediaType.GAME
            elif isinstance(media, raw.types.MessageMediaGiveaway):
                giveaway = await types.Giveaway._parse(client, media, chats)
                media_type = enums.MessageMediaType.GIVEAWAY
            elif isinstance(media, raw.types.MessageMediaGiveawayResults):
                giveaway_winners = await types.GiveawayWinners._parse(client, media, users, chats)
                media_type = enums.MessageMediaType.GIVEAWAY_WINNERS
            elif isinstance(media, raw.types.MessageMediaInvoice):
                invoice = types.Invoice._parse(client, media)
                media_type = enums.MessageMediaType.INVOICE
            elif isinstance(media, raw.types.MessageMediaStory):
                story = await types.Story._parse(client, media, media.peer, users, chats)
                media_type = enums.MessageMediaType.STORY
            elif isinstance(media, raw.types.MessageMediaDocument):
                doc = media.document
                has_media_spoiler = media.spoiler

                if isinstance(doc, raw.types.Document):
                    attributes = {type(i): i for i in doc.attributes}

                    file_name = getattr(
                        attributes.get(raw.types.DocumentAttributeFilename, None), "file_name", None
                    )

                    if raw.types.DocumentAttributeAnimated in attributes:
                        video_attributes = attributes.get(raw.types.DocumentAttributeVideo, None)

                        if video_attributes and video_attributes.round_message:
                            video_note = types.VideoNote._parse(
                                client, doc, video_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VIDEO_NOTE
                        else:
                            animation = types.Animation._parse(
                                client, doc, video_attributes, file_name
                            )
                            media_type = enums.MessageMediaType.ANIMATION
                    elif raw.types.DocumentAttributeSticker in attributes:
                        sticker = await types.Sticker._parse(client, doc, attributes)
                        media_type = enums.MessageMediaType.STICKER
                    elif raw.types.DocumentAttributeVideo in attributes:
                        video_attributes = attributes[raw.types.DocumentAttributeVideo]

                        if video_attributes.round_message:
                            video_note = types.VideoNote._parse(
                                client, doc, video_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VIDEO_NOTE
                        else:
                            video = types.Video._parse(
                                client,
                                doc,
                                video_attributes,
                                file_name,
                                media.ttl_seconds,
                                media.video_cover,
                                media.video_timestamp,
                                media.alt_documents,
                            )
                            media_type = enums.MessageMediaType.VIDEO
                    elif raw.types.DocumentAttributeAudio in attributes:
                        audio_attributes = attributes[raw.types.DocumentAttributeAudio]

                        if audio_attributes.voice:
                            voice = types.Voice._parse(
                                client, doc, audio_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VOICE
                        else:
                            audio = types.Audio._parse(client, doc, audio_attributes, file_name)
                            media_type = enums.MessageMediaType.AUDIO
                    else:
                        document = types.Document._parse(client, doc, file_name)
                        media_type = enums.MessageMediaType.DOCUMENT
            elif isinstance(media, raw.types.MessageMediaWebPage):
                media_type = enums.MessageMediaType.WEB_PAGE

                web_page = (
                    types.WebPage._parse(client, media)
                    if not isinstance(media.webpage, raw.types.WebPageNotModified)
                    else None
                )
            elif isinstance(media, raw.types.MessageMediaPoll):
                poll = await types.Poll._parse(
                    client,
                    media,
                    description=await types.FormattedText._parse(
                        client,
                        raw.types.TextWithEntities(
                            text=message.message,
                            entities=message.entities or [],
                        ),
                    )
                    if message.message
                    else None,
                    users=users,
                    chats=chats,
                )
                media_type = enums.MessageMediaType.POLL
            elif isinstance(media, raw.types.MessageMediaDice):
                dice = types.Dice._parse(client, media)
                media_type = enums.MessageMediaType.DICE
            elif isinstance(media, raw.types.MessageMediaPaidMedia):
                paid_media = types.PaidMediaInfo._parse(client, media)
                media_type = enums.MessageMediaType.PAID_MEDIA
            elif isinstance(media, raw.types.MessageMediaWidget):
                widget = types.Widget._parse(media)
                media_type = enums.MessageMediaType.WIDGET
            elif isinstance(media, raw.types.MessageMediaToDo):
                media_type = enums.MessageMediaType.CHECKLIST
                checklist = await types.Checklist._parse(client, media, users, chats)
            else:
                media_type = enums.MessageMediaType.UNSUPPORTED
                media = None

        link_preview_options: types.LinkPreviewOptions | None = None
        preview_web_page = getattr(media, "webpage", None)
        preview_url = getattr(preview_web_page, "url", utils.get_first_url(message.message))

        if isinstance(media, raw.types.MessageMediaWebPage) and not isinstance(
            media.webpage,
            raw.types.WebPageNotModified,
        ):
            link_preview_options = types.LinkPreviewOptions._parse(
                media,
                invert_media=message.invert_media,
            )
        elif preview_url:
            link_preview_options = types.LinkPreviewOptions(
                is_disabled=True,
                url=preview_url,
                show_above_text=message.invert_media,
            )

        reply_markup = message.reply_markup

        if reply_markup:
            if isinstance(reply_markup, raw.types.ReplyKeyboardForceReply):
                reply_markup = types.ForceReply.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyKeyboardMarkup):
                reply_markup = types.ReplyKeyboardMarkup.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyInlineMarkup):
                reply_markup = types.InlineKeyboardMarkup.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyKeyboardHide):
                reply_markup = types.ReplyKeyboardRemove.read(reply_markup)
            else:
                reply_markup = None

        reactions = (
            await types.MessageReactions._parse(client, message.reactions, users, chats)
            if message.reactions is not None
            else None
        )

        raw_sender_business_bot = users.get(getattr(message, "via_business_bot_id", None))
        raw_via_bot = users.get(message.via_bot_id)
        # User and channel ids overlap, so the caller's own peer picks the map it is read from.
        raw_guest_bot_caller = (
            types.Chat._find_peer_chat(
                message.guestchat_via_from,
                users=users,
                chats=chats,
            )
            if message.guestchat_via_from is not None
            else None
        )

        raw_guest_bot_caller_user = (
            raw_guest_bot_caller if isinstance(raw_guest_bot_caller, raw.types.User) else None
        )

        raw_guest_bot_caller_chat = (
            raw_guest_bot_caller
            if raw_guest_bot_caller is not None
            and not isinstance(raw_guest_bot_caller, raw.types.User)
            else None
        )

        parsed_message = Message(
            id=message.id,
            effect_id=getattr(message, "effect", None),
            rich_message=await types.RichMessage._parse(client, message.rich_message, users, chats),
            date=utils.timestamp_to_datetime(message.date),
            guest_query_id=str(guest_query_id) if guest_query_id else None,
            chat=chat,
            from_user=from_user,
            sender_chat=sender_chat,
            sender_business_bot=await types.User._parse(client, raw_sender_business_bot)
            if raw_sender_business_bot is not None
            else None,
            sender_tag=message.from_rank,
            text=(
                Str(message.message).init(entities) or None
                if media is None or web_page is not None
                else None
            ),
            caption=(
                Str(message.message).init(entities) or None
                if media is not None and web_page is None
                else None
            ),
            entities=(entities or None if media is None or web_page is not None else None),
            caption_entities=(entities or None if media is not None and web_page is None else None),
            author_signature=message.post_author,
            is_paid_post=bool(getattr(message.suggested_post, "price", None)),
            has_protected_content=message.noforwards,
            has_media_spoiler=has_media_spoiler,
            forward_origin=forward_origin,
            mentioned=message.mentioned,
            scheduled=is_scheduled,
            from_scheduled=message.from_scheduled,
            media=media_type,
            paid_media=paid_media,
            checklist=checklist,
            show_caption_above_media=message.invert_media,
            edit_date=utils.timestamp_to_datetime(message.edit_date),
            edit_hidden=message.edit_hide,
            media_group_id=message.grouped_id,
            photo=photo,
            live_photo=live_photo,
            location=location,
            contact=contact,
            venue=venue,
            audio=audio,
            voice=voice,
            widget=widget,
            animation=animation,
            game=game,
            giveaway=giveaway,
            giveaway_winners=giveaway_winners,
            invoice=invoice,
            story=story,
            video=video,
            video_processing_pending=message.video_processing_pending,
            video_note=video_note,
            sticker=sticker,
            document=document,
            web_page=web_page,
            link_preview_options=link_preview_options,
            poll=poll,
            dice=dice,
            views=message.views,
            forwards=message.forwards,
            sender_boost_count=message.from_boosts_applied,
            via_bot=await types.User._parse(client, raw_via_bot)
            if raw_via_bot is not None
            else None,
            outgoing=message.out,
            business_connection_id=business_connection_id,
            reply_markup=reply_markup,
            reactions=reactions,
            from_offline=message.offline,
            send_paid_messages_stars=message.paid_message_stars,
            unread_media=message.media_unread,
            silent=message.silent,
            pinned=message.pinned,
            restriction_reason=types.List(
                types.RestrictionReason._parse(reason)
                for reason in getattr(message, "restriction_reason", None) or []
            )
            or None,
            fact_check=await types.FactCheck._parse(client, message.factcheck, users)
            if message.factcheck is not None
            else None,
            suggested_post_info=types.SuggestedPostInfo._parse(message.suggested_post)
            if message.suggested_post is not None
            else None,
            channel_post=message.post,
            repeat_period=message.schedule_repeat_period,
            summary_language_code=message.summary_from_language,
            guest_bot_caller_user=await types.User._parse(client, raw_guest_bot_caller_user)
            if raw_guest_bot_caller_user is not None
            else None,
            guest_bot_caller_chat=await types.Chat._parse_chat(client, raw_guest_bot_caller_chat)
            if raw_guest_bot_caller_chat is not None
            else None,
            raw=message,
            client=client,
        )

        if forward_header and forward_header.saved_from_peer and forward_header.saved_from_msg_id:
            saved_from_peer_id = utils.get_raw_peer_id(forward_header.saved_from_peer)
            saved_from_peer_chat = chats.get(saved_from_peer_id)
            if (
                isinstance(saved_from_peer_chat, raw.types.Channel)
                and not saved_from_peer_chat.megagroup
            ):
                parsed_message.automatic_forward = True

        if message.reply_to:
            parsed_message = await types.Message.__parse_reply(
                client=client,
                parsed_message=parsed_message,
                message=message,
                users=users,
                chats=chats,
                replies=replies,
                business_connection_id=business_connection_id,
                raw_reply_to_message=raw_reply_to_message,
            )

        raw_topic = topics.get(parsed_message.message_thread_id) if topics else None

        if raw_topic is not None:
            parsed_message.topic = await types.ForumTopic._parse(
                client,
                raw_topic,
                users=users,
                chats=chats,
            )

            if parsed_message.topic and parsed_message.chat:
                await client.topic_cache.set(
                    (parsed_message.chat.id, parsed_message.topic.id), parsed_message.topic
                )

        if parsed_message.chat and parsed_message.chat.is_forum and not parsed_message.topic:
            parsed_topic = await client.topic_cache.get(
                (parsed_message.chat.id, parsed_message.message_thread_id)
            )

            if parsed_topic:
                parsed_message.topic = parsed_topic
            elif (
                client.fetch_topics
                and client.me
                and not client.me.is_bot
                and parsed_message.chat.id is not None
            ):
                try:
                    parsed_message.topic = await client.get_forum_topics_by_id(
                        chat_id=parsed_message.chat.id,
                        topic_ids=parsed_message.message_thread_id or 1,
                    )

                    if parsed_message.topic:
                        await client.topic_cache.set(
                            (parsed_message.chat.id, parsed_message.topic.id), parsed_message.topic
                        )
                except (ChannelPrivate, ChannelForumMissing):
                    pass

        if chat and chat.type == enums.ChatType.DIRECT and message.saved_peer_id:
            parsed_message.direct_messages_topic_id = message.saved_peer_id.user_id

            parsed_topic = await client.topic_cache.get(
                (parsed_message.chat.id, parsed_message.direct_messages_topic_id)
            )

            if parsed_topic:
                parsed_message.topic = parsed_topic
            elif (
                client.fetch_topics
                and client.me
                and not client.me.is_bot
                and parsed_message.chat.id is not None
            ):
                try:
                    parsed_message.topic = await client.get_direct_messages_topics_by_id(
                        chat_id=parsed_message.chat.id,
                        topic_ids=parsed_message.direct_messages_topic_id,
                    )

                    if parsed_message.topic:
                        await client.topic_cache.set(
                            (parsed_message.chat.id, parsed_message.topic.id), parsed_message.topic
                        )
                except (ChannelPrivate, ChatAdminRequired):
                    pass

        if parsed_message.chat and not parsed_message.poll:  # Do not cache poll messages
            await client.message_cache.set(
                (parsed_message.chat.id, parsed_message.id), parsed_message
            )

        return parsed_message

    @staticmethod
    async def _parse_ephemeral_message(
        client: pyrogram.Client,
        message: raw.types.EphemeralMessage,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
        replies: int = 1,
    ) -> Message:
        await Message._fetch_private_chat_users(
            client,
            message=message,
            users=users,
        )

        # User and channel ids overlap, so the sender is a user only when its own peer says so.
        raw_sender = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=False,
        )

        from_user = (
            await types.User._parse(client, raw_sender)
            if isinstance(raw_sender, raw.types.User)
            else None
        )

        sender_chat = (
            await types.Chat._parse_chat(client, raw_sender)
            if from_user is None and raw_sender is not None
            else None
        )

        raw_chat = types.Chat._find_message_chat(
            message,
            users=users,
            chats=chats,
            is_chat=True,
        )

        chat = await types.Chat._parse_chat(client, raw_chat) if raw_chat is not None else None

        entities = types.List(
            filter(
                lambda x: x is not None,
                [
                    await types.MessageEntity._parse(client, entity, users)
                    for entity in message.entities or []
                ],
            )
        )

        photo = None
        live_photo = None
        location = None
        contact = None
        venue = None
        game = None
        giveaway = None
        giveaway_winners = None
        invoice = None
        story = None
        audio = None
        voice = None
        widget = None
        animation = None
        video = None
        video_note = None
        sticker = None
        document = None
        web_page = None
        link_preview_options = None
        poll = None
        dice = None
        paid_media = None
        checklist = None

        media = message.media
        media_type = None
        has_media_spoiler = None

        if media:
            if isinstance(media, raw.types.MessageMediaPhoto):
                if media.live_photo:
                    doc = media.video

                    if isinstance(doc, raw.types.Document):
                        attributes = {type(i): i for i in doc.attributes}

                        if raw.types.DocumentAttributeVideo in attributes:
                            video_attributes = attributes[raw.types.DocumentAttributeVideo]

                            live_photo = types.LivePhoto._parse(client, doc, video_attributes)

                    media_type = enums.MessageMediaType.LIVE_PHOTO
                else:
                    media_type = enums.MessageMediaType.PHOTO

                photo = types.Photo._parse(client, media.photo, media.ttl_seconds)
                has_media_spoiler = media.spoiler
            elif isinstance(media, raw.types.MessageMediaGeo):
                location = (
                    types.Location._parse(media.geo)
                    if isinstance(media.geo, raw.types.GeoPoint)
                    else None
                )

                media_type = enums.MessageMediaType.LOCATION
            elif isinstance(media, raw.types.MessageMediaGeoLive):
                location = types.Location._parse(media)
                media_type = enums.MessageMediaType.LOCATION
            elif isinstance(media, raw.types.MessageMediaContact):
                contact = types.Contact._parse(client, media)
                media_type = enums.MessageMediaType.CONTACT
            elif isinstance(media, raw.types.MessageMediaVenue):
                venue = types.Venue._parse(client, media)
                media_type = enums.MessageMediaType.VENUE
            elif isinstance(media, raw.types.MessageMediaGame):
                game = types.Game._parse(client, media)
                media_type = enums.MessageMediaType.GAME
            elif isinstance(media, raw.types.MessageMediaGiveaway):
                giveaway = await types.Giveaway._parse(client, media, chats)
                media_type = enums.MessageMediaType.GIVEAWAY
            elif isinstance(media, raw.types.MessageMediaGiveawayResults):
                giveaway_winners = await types.GiveawayWinners._parse(client, media, users, chats)
                media_type = enums.MessageMediaType.GIVEAWAY_WINNERS
            elif isinstance(media, raw.types.MessageMediaInvoice):
                invoice = types.Invoice._parse(client, media)
                media_type = enums.MessageMediaType.INVOICE
            elif isinstance(media, raw.types.MessageMediaStory):
                story = await types.Story._parse(client, media, media.peer, users, chats)
                media_type = enums.MessageMediaType.STORY
            elif isinstance(media, raw.types.MessageMediaDocument):
                doc = media.document
                has_media_spoiler = media.spoiler

                if isinstance(doc, raw.types.Document):
                    attributes = {type(i): i for i in doc.attributes}

                    file_name = getattr(
                        attributes.get(raw.types.DocumentAttributeFilename, None), "file_name", None
                    )

                    if raw.types.DocumentAttributeAnimated in attributes:
                        video_attributes = attributes.get(raw.types.DocumentAttributeVideo, None)

                        if video_attributes and video_attributes.round_message:
                            video_note = types.VideoNote._parse(
                                client, doc, video_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VIDEO_NOTE
                        else:
                            animation = types.Animation._parse(
                                client, doc, video_attributes, file_name
                            )
                            media_type = enums.MessageMediaType.ANIMATION
                    elif raw.types.DocumentAttributeSticker in attributes:
                        sticker = await types.Sticker._parse(client, doc, attributes)
                        media_type = enums.MessageMediaType.STICKER
                    elif raw.types.DocumentAttributeVideo in attributes:
                        video_attributes = attributes[raw.types.DocumentAttributeVideo]

                        if video_attributes.round_message:
                            video_note = types.VideoNote._parse(
                                client, doc, video_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VIDEO_NOTE
                        else:
                            video = types.Video._parse(
                                client,
                                doc,
                                video_attributes,
                                file_name,
                                media.ttl_seconds,
                                media.video_cover,
                                media.video_timestamp,
                                media.alt_documents,
                            )
                            media_type = enums.MessageMediaType.VIDEO
                    elif raw.types.DocumentAttributeAudio in attributes:
                        audio_attributes = attributes[raw.types.DocumentAttributeAudio]

                        if audio_attributes.voice:
                            voice = types.Voice._parse(
                                client, doc, audio_attributes, media.ttl_seconds
                            )
                            media_type = enums.MessageMediaType.VOICE
                        else:
                            audio = types.Audio._parse(client, doc, audio_attributes, file_name)
                            media_type = enums.MessageMediaType.AUDIO
                    else:
                        document = types.Document._parse(client, doc, file_name)
                        media_type = enums.MessageMediaType.DOCUMENT
            elif isinstance(media, raw.types.MessageMediaWebPage):
                media_type = enums.MessageMediaType.WEB_PAGE

                web_page = (
                    types.WebPage._parse(client, media)
                    if not isinstance(media.webpage, raw.types.WebPageNotModified)
                    else None
                )
            elif isinstance(media, raw.types.MessageMediaPoll):
                poll = await types.Poll._parse(
                    client,
                    media,
                    description=await types.FormattedText._parse(
                        client,
                        raw.types.TextWithEntities(
                            text=message.message,
                            entities=message.entities or [],
                        ),
                    )
                    if message.message
                    else None,
                    users=users,
                    chats=chats,
                )
                media_type = enums.MessageMediaType.POLL
            elif isinstance(media, raw.types.MessageMediaDice):
                dice = types.Dice._parse(client, media)
                media_type = enums.MessageMediaType.DICE
            elif isinstance(media, raw.types.MessageMediaPaidMedia):
                paid_media = types.PaidMediaInfo._parse(client, media)
                media_type = enums.MessageMediaType.PAID_MEDIA
            elif isinstance(media, raw.types.MessageMediaWidget):
                widget = types.Widget._parse(media)
                media_type = enums.MessageMediaType.WIDGET
            elif isinstance(media, raw.types.MessageMediaToDo):
                media_type = enums.MessageMediaType.CHECKLIST
                checklist = await types.Checklist._parse(client, media, users, chats)
            else:
                media_type = enums.MessageMediaType.UNSUPPORTED
                media = None

        link_preview_options: types.LinkPreviewOptions | None = None
        preview_web_page = getattr(media, "webpage", None)
        preview_url = getattr(preview_web_page, "url", utils.get_first_url(message.message))

        if isinstance(media, raw.types.MessageMediaWebPage) and not isinstance(
            media.webpage,
            raw.types.WebPageNotModified,
        ):
            link_preview_options = types.LinkPreviewOptions._parse(media)
        elif preview_url:
            link_preview_options = types.LinkPreviewOptions(
                is_disabled=True,
                url=preview_url,
            )

        reply_markup = message.reply_markup

        if reply_markup:
            if isinstance(reply_markup, raw.types.ReplyKeyboardForceReply):
                reply_markup = types.ForceReply.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyKeyboardMarkup):
                reply_markup = types.ReplyKeyboardMarkup.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyInlineMarkup):
                reply_markup = types.InlineKeyboardMarkup.read(reply_markup)
            elif isinstance(reply_markup, raw.types.ReplyKeyboardHide):
                reply_markup = types.ReplyKeyboardRemove.read(reply_markup)
            else:
                reply_markup = None

        raw_receiver_user = users.get(message.receiver_id)

        parsed_message = Message(
            id=0,
            ephemeral_message_id=message.id,
            date=utils.timestamp_to_datetime(message.date),
            chat=chat,
            from_user=from_user,
            sender_chat=sender_chat,
            receiver_user=await types.User._parse(client, raw_receiver_user)
            if raw_receiver_user is not None
            else None,
            text=(
                Str(message.message).init(entities) or None
                if media is None or web_page is not None
                else None
            ),
            caption=(
                Str(message.message).init(entities) or None
                if media is not None and web_page is None
                else None
            ),
            entities=(entities or None if media is None or web_page is not None else None),
            caption_entities=(entities or None if media is not None and web_page is None else None),
            has_media_spoiler=has_media_spoiler,
            media=media_type,
            paid_media=paid_media,
            checklist=checklist,
            photo=photo,
            live_photo=live_photo,
            location=location,
            contact=contact,
            venue=venue,
            audio=audio,
            voice=voice,
            widget=widget,
            animation=animation,
            game=game,
            giveaway=giveaway,
            giveaway_winners=giveaway_winners,
            invoice=invoice,
            story=story,
            video=video,
            video_note=video_note,
            sticker=sticker,
            document=document,
            web_page=web_page,
            link_preview_options=link_preview_options,
            poll=poll,
            dice=dice,
            outgoing=message.out,
            reply_markup=reply_markup,
            raw=message,
            client=client,
        )

        if message.reply_to:
            parsed_message = await types.Message.__parse_reply(
                client=client,
                parsed_message=parsed_message,
                message=message,
                users=users,
                chats=chats,
                replies=replies,
            )

        if parsed_message.chat and parsed_message.chat.is_forum and not parsed_message.topic:
            parsed_topic = await client.topic_cache.get(
                (parsed_message.chat.id, parsed_message.message_thread_id)
            )

            if parsed_topic:
                parsed_message.topic = parsed_topic
            elif (
                client.fetch_topics
                and client.me
                and not client.me.is_bot
                and parsed_message.chat.id is not None
            ):
                try:
                    parsed_message.topic = await client.get_forum_topics_by_id(
                        chat_id=parsed_message.chat.id,
                        topic_ids=parsed_message.message_thread_id or 1,
                    )

                    if parsed_message.topic:
                        await client.topic_cache.set(
                            (parsed_message.chat.id, parsed_message.topic.id), parsed_message.topic
                        )
                except (ChannelPrivate, ChannelForumMissing):
                    pass

        if parsed_message.chat and not parsed_message.poll:  # Do not cache poll messages
            await client.message_cache.set(
                (parsed_message.chat.id, parsed_message.id), parsed_message
            )

        return parsed_message

    @staticmethod
    async def __parse_reply(
        client: pyrogram.Client,
        parsed_message: Message,
        message: raw.base.Message,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
        replies: int = 1,
        business_connection_id: str | None = None,
        raw_reply_to_message: raw.base.Message | None = None,
    ):
        if isinstance(message.reply_to, raw.types.MessageReplyHeader):
            parsed_message.reply_to_message_id = message.reply_to.reply_to_msg_id
            parsed_message.reply_to_top_message_id = message.reply_to.reply_to_top_id
            parsed_message.reply_to_checklist_task_id = message.reply_to.todo_item_id
            parsed_message.reply_to_poll_option_id = (
                message.reply_to.poll_option.decode()
                if message.reply_to.poll_option is not None
                else None
            )

            if raw_reply_to_message is not None:  # For business bots only
                parsed_message.reply_to_message = await types.Message._parse(
                    client=client,
                    message=raw_reply_to_message,
                    users=users,
                    chats=chats,
                    business_connection_id=business_connection_id,
                    replies=0,
                )
            elif replies and message.reply_to.reply_to_msg_id is not None:
                if message.reply_to.reply_to_peer_id:
                    key = (
                        utils.get_peer_id(message.reply_to.reply_to_peer_id),
                        message.reply_to.reply_to_msg_id,
                    )
                    reply_to_params = {"chat_id": key[0], "message_ids": key[1]}
                elif parsed_message.chat is not None:
                    key = (parsed_message.chat.id, parsed_message.reply_to_message_id)
                    reply_to_params = {"chat_id": key[0], "message_ids": message.id, "reply": True}
                else:
                    # The chat peer was not in `users`/`chats`, so there is no chat id to look
                    #  the reply up by; keep `reply_to_message_id` and leave the message unset.
                    key = reply_to_params = None

                parsed_message.reply_to_message = await client.message_cache.get(key)

                if client.fetch_replies and reply_to_params and not parsed_message.reply_to_message:
                    with contextlib.suppress(ChannelPrivate, ChannelInvalid, MessageIdsEmpty):
                        # `reply_to_params` holds a valid `(chat_id, message_ids)` or
                        #  `(chat_id, reply=True)` shape per branch above; a dict unpack
                        #  cannot be matched against the overloads statically.
                        parsed_message.reply_to_message = await client.get_messages(  # ty: ignore[no-matching-overload]
                            replies=replies - 1, **reply_to_params
                        )

            if message.reply_to.forum_topic:
                parsed_message.topic_message = True

                if message.reply_to.reply_to_top_id:
                    parsed_message.message_thread_id = message.reply_to.reply_to_top_id
                elif message.reply_to.reply_to_msg_id:
                    parsed_message.message_thread_id = message.reply_to.reply_to_msg_id
                else:
                    parsed_message.message_thread_id = 1

            if message.reply_to.quote or message.reply_to.quote_rich:
                parsed_message.quote = await types.TextQuote._parse(client, users, message.reply_to)

            if message.reply_to.reply_from:
                parsed_message.external_reply = await types.ExternalReplyInfo._parse(
                    client, message.reply_to, users, chats
                )
        elif isinstance(message.reply_to, raw.types.MessageReplyStoryHeader):
            parsed_message.reply_to_story_id = message.reply_to.story_id
            parsed_message.reply_to_story_user_id = utils.get_peer_id(message.reply_to.peer)

            if client.fetch_stories and client.me and not client.me.is_bot:
                parsed_message.reply_to_story = await client.get_stories(
                    utils.get_peer_id(message.reply_to.peer), message.reply_to.story_id
                )

        return parsed_message

    @staticmethod
    async def _parse(
        client: pyrogram.Client,
        message: raw.base.Message | raw.base.EphemeralMessage,
        users: dict[int, raw.base.User],
        chats: dict[int, raw.base.Chat],
        topics: dict[int, raw.base.ForumTopic] | None = None,
        is_scheduled: bool = False,
        replies: int = 1,
        business_connection_id: str | None = None,
        guest_query_id: str | None = None,
        raw_reply_to_message: raw.base.Message | None = None,
    ) -> Message:
        if isinstance(message, raw.types.MessageEmpty):
            return Message(
                id=message.id,
                empty=True,
                business_connection_id=business_connection_id,
                raw=message,
                client=client,
            )

        if isinstance(message, raw.types.MessageService):
            return await types.Message._parse_service(
                client=client,
                message=message,
                users=users,
                chats=chats,
                replies=replies,
                business_connection_id=business_connection_id,
                raw_reply_to_message=raw_reply_to_message,
            )

        if isinstance(message, raw.types.Message):
            return await types.Message._parse_message(
                client=client,
                message=message,
                users=users,
                chats=chats,
                topics=topics,
                is_scheduled=is_scheduled,
                replies=replies,
                business_connection_id=business_connection_id,
                guest_query_id=guest_query_id,
                raw_reply_to_message=raw_reply_to_message,
            )

        if isinstance(message, raw.types.EphemeralMessage):
            return await types.Message._parse_ephemeral_message(
                client=client,
                message=message,
                users=users,
                chats=chats,
                replies=replies,
            )

    @property
    def link(self) -> str:
        if self.chat.type in (enums.ChatType.PRIVATE, enums.ChatType.BOT):
            if self.message_thread_id:
                username = self.chat.username if self.chat.type == enums.ChatType.BOT else None

                if username:
                    return f"https://t.me/{username}/{self.message_thread_id}"
            return ""

        if self.chat.username:
            if self.message_thread_id:
                return f"https://t.me/{self.chat.username}/{self.message_thread_id}/{self.id}"
            else:
                return f"https://t.me/{self.chat.username}/{self.id}"
        else:
            if self.message_thread_id:
                return f"https://t.me/c/{utils.get_channel_id(self.chat.id)}/{self.message_thread_id}/{self.id}"
            else:
                return f"https://t.me/c/{utils.get_channel_id(self.chat.id)}/{self.id}"

    @property
    def sender(self) -> types.User | types.Chat | None:
        return self.from_user or self.sender_chat

    @property
    def content(self) -> Str:
        return self.text or self.caption or Str("").init([])

    @property
    def md_text(self) -> str:
        return self.content.markdown

    @property
    def html_text(self) -> str:
        return self.content.html

    # region Deprecated
    # TODO: Remove later

    @property
    def forward_from(self) -> types.User | None:
        log.warning(
            "`message.forward_from` is deprecated and will be removed in future updates. Use `message.forward_origin.sender_user` instead."
        )
        return getattr(self.forward_origin, "sender_user", None)

    @property
    def forward_sender_name(self) -> str | None:
        log.warning(
            "`message.forward_sender_name` property is deprecated and will be removed in future updates. Use `message.forward_origin.sender_user_name` instead."
        )
        return getattr(self.forward_origin, "sender_user_name", None)

    @property
    def forward_from_chat(self) -> types.Chat | None:
        log.warning(
            "`message.forward_from_chat` property is deprecated and will be removed in future updates. Use `message.forward_origin.chat.sender_chat` instead."
        )
        return getattr(
            self.forward_origin, "chat", getattr(self.forward_origin, "sender_chat", None)
        )

    @property
    def forward_from_message_id(self) -> int | None:
        log.warning(
            "`message.forward_from_message_id` property is deprecated and will be removed in future updates. Use `message.forward_origin.message_id` instead."
        )
        return getattr(self.forward_origin, "message_id", None)

    @property
    def forward_signature(self) -> str | None:
        log.warning(
            "`message.forward_signature` property is deprecated and will be removed in future updates. Use `message.forward_origin.author_signature` instead."
        )
        return getattr(self.forward_origin, "author_signature", None)

    @property
    def forward_date(self) -> datetime | None:
        log.warning(
            "`message.forward_date` property is deprecated and will be removed in future updates. Use `message.forward_origin.date` instead."
        )
        return getattr(self.forward_origin, "date", None)

    # endregion

    async def reply_animation(
        self,
        animation: PathType | BinaryIO,
        caption: str = "",
        unsave: bool = False,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_animation` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            animation (``str``):
                Animation to send.
                Pass a file_id as string to send an animation that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an animation from the Internet, or
                pass a file path as string to upload a new animation that exists on your local machine.

            caption (``str``, *optional*):
                Animation caption, 0-1024 characters.

            unsave (``bool``, *optional*):
                By default, the server will save into your own collection any new animation you send.
                Pass True to automatically unsave the sent animation. Defaults to False.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the animation needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            duration (``int``, *optional*):
                Duration of sent animation in seconds.

            width (``int``, *optional*):
                Animation width.

            height (``int``, *optional*):
                Animation height.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the animation file sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the animation sent.
                Defaults to file's path basename.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_animation(
            chat_id=self.chat.id,
            animation=animation,
            caption=caption,
            unsave=unsave,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            duration=duration,
            width=width,
            height=height,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_animation(
        self,
        animation: PathType | BinaryIO,
        caption: str = "",
        unsave: bool = False,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_animation` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            animation (``str``):
                Animation to send.
                Pass a file_id as string to send an animation that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an animation from the Internet, or
                pass a file path as string to upload a new animation that exists on your local machine.

            caption (``str``, *optional*):
                Animation caption, 0-1024 characters.

            unsave (``bool``, *optional*):
                By default, the server will save into your own collection any new animation you send.
                Pass True to automatically unsave the sent animation. Defaults to False.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the animation needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            duration (``int``, *optional*):
                Duration of sent animation in seconds.

            width (``int``, *optional*):
                Animation width.

            height (``int``, *optional*):
                Animation height.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the animation file sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the animation sent.
                Defaults to file's path basename.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_animation(
            chat_id=self.chat.id,
            animation=animation,
            caption=caption,
            unsave=unsave,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            duration=duration,
            width=width,
            height=height,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_audio(
        self,
        audio: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        duration: int = 0,
        performer: str | None = None,
        title: str | None = None,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_audio` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            audio (``str``):
                Audio file to send.
                Pass a file_id as string to send an audio file that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an audio file from the Internet, or
                pass a file path as string to upload a new audio file that exists on your local machine.

            caption (``str``, *optional*):
                Audio caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            duration (``int``, *optional*):
                Duration of the audio in seconds.

            performer (``str``, *optional*):
                Performer.

            title (``str``, *optional*):
                Track name.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the music file album cover.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the audio sent.
                Defaults to file's path basename.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_audio(
            chat_id=self.chat.id,
            audio=audio,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            performer=performer,
            title=title,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_audio(
        self,
        audio: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        duration: int = 0,
        performer: str | None = None,
        title: str | None = None,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_audio` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            audio (``str``):
                Audio file to send.
                Pass a file_id as string to send an audio file that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an audio file from the Internet, or
                pass a file path as string to upload a new audio file that exists on your local machine.

            caption (``str``, *optional*):
                Audio caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            duration (``int``, *optional*):
                Duration of the audio in seconds.

            performer (``str``, *optional*):
                Performer.

            title (``str``, *optional*):
                Track name.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the music file album cover.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the audio sent.
                Defaults to file's path basename.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_audio(
            chat_id=self.chat.id,
            audio=audio,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            performer=performer,
            title=title,
            thumb=thumb,
            file_name=file_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_contact(
        self,
        phone_number: str,
        first_name: str,
        last_name: str | None = None,
        vcard: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_contact` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            phone_number (``str``):
                Contact's phone number.

            first_name (``str``):
                Contact's first name.

            last_name (``str``, *optional*):
                Contact's last name.

            vcard (``str``, *optional*):
                Additional data about the contact in the form of a vCard, 0-2048 bytes

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_contact(
            chat_id=self.chat.id,
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name,
            vcard=vcard,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_contact(
        self,
        phone_number: str,
        first_name: str,
        last_name: str | None = None,
        vcard: str | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_contact` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            phone_number (``str``):
                Contact's phone number.

            first_name (``str``):
                Contact's first name.

            last_name (``str``, *optional*):
                Contact's last name.

            vcard (``str``, *optional*):
                Additional data about the contact in the form of a vCard, 0-2048 bytes

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_contact(
            chat_id=self.chat.id,
            phone_number=phone_number,
            first_name=first_name,
            last_name=last_name,
            vcard=vcard,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_document(
        self,
        document: PathType | BinaryIO,
        thumb: PathType | BinaryIO | None = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        file_name: str | None = None,
        force_document: bool | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_document` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            document (``str``):
                File to send.
                Pass a file_id as string to send a file that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a file from the Internet, or
                pass a file path as string to upload a new file that exists on your local machine.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the file sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            caption (``str``, *optional*):
                Document caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            file_name (``str``, *optional*):
                File name of the document sent.
                Defaults to file's path basename.

            force_document (``bool``, *optional*):
                Pass True to force sending files as document. Useful for video files that need to be sent as
                document messages instead of video messages.
                Defaults to False.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_document(
            chat_id=self.chat.id,
            document=document,
            thumb=thumb,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            file_name=file_name,
            force_document=force_document,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_document(
        self,
        document: PathType | BinaryIO,
        thumb: PathType | BinaryIO | None = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        file_name: str | None = None,
        force_document: bool | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_document` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            document (``str``):
                File to send.
                Pass a file_id as string to send a file that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a file from the Internet, or
                pass a file path as string to upload a new file that exists on your local machine.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the file sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            caption (``str``, *optional*):
                Document caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            file_name (``str``, *optional*):
                File name of the document sent.
                Defaults to file's path basename.

            force_document (``bool``, *optional*):
                Pass True to force sending files as document. Useful for video files that need to be sent as
                document messages instead of video messages.
                Defaults to False.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_document(
            chat_id=self.chat.id,
            document=document,
            thumb=thumb,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            file_name=file_name,
            force_document=force_document,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_game(
        self,
        game_short_name: str,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_game` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * reply_parameters

        Example:
            .. code-block:: python

                await message.reply_game("lumberjack")

        Parameters:
            game_short_name (``str``):
                Short name of the game, serves as the unique identifier for the game. Set up your games via Botfather.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An object for an inline keyboard. If empty, one ‘Play game_title’ button will be shown automatically.
                If not empty, the first button must launch the game.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_game(
            chat_id=self.chat.id,
            game_short_name=game_short_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            effect_id=effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            reply_markup=reply_markup,
        )

    async def answer_game(
        self,
        game_short_name: str,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_game` will automatically fill method attributes:

        * chat_id
        * message_thread_id

        Example:
            .. code-block:: python

                await message.reply_game("lumberjack")

        Parameters:
            game_short_name (``str``):
                Short name of the game, serves as the unique identifier for the game. Set up your games via Botfather.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An object for an inline keyboard. If empty, one ‘Play game_title’ button will be shown automatically.
                If not empty, the first button must launch the game.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_game(
            chat_id=self.chat.id,
            game_short_name=game_short_name,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            reply_markup=reply_markup,
        )

    async def reply_invoice(
        self,
        title: str,
        description: str,
        payload: str | bytes,
        currency: str,
        prices: list[types.LabeledPrice],
        provider_token: str | None = None,
        max_tip_amount: int | None = None,
        suggested_tip_amounts: list[int] | None = None,
        start_parameter: str | None = None,
        provider_data: str | None = None,
        photo_url: str | None = None,
        photo_size: int | None = None,
        photo_width: int | None = None,
        photo_height: int | None = None,
        need_name: bool | None = None,
        need_phone_number: bool | None = None,
        need_email: bool | None = None,
        need_shipping_address: bool | None = None,
        send_phone_number_to_provider: bool | None = None,
        send_email_to_provider: bool | None = None,
        is_flexible: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        message_effect_id: int | None = None,
        allow_paid_broadcast: bool | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        subscription_expiration_date: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_invoice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * reply_parameters

        Parameters:
            title (``str``):
                Product name, 1-32 characters.

            description (``str``):
                Product description, 1-255 characters.

            payload (``str`` | ``bytes``):
                Bot-defined invoice payload, 1-128 bytes. This will not be displayed to the user, use for your internal processes.

            currency (``str``):
                Three-letter ISO 4217 currency code, see `more on currencies <https://core.telegram.org/bots/payments#supported-currencies>`_. Pass ``XTR`` for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            prices (List of :obj:`~pyrogram.types.LabeledPrice`):
                Price breakdown, a JSON-serialized list of components (e.g. product price, tax, discount, delivery cost, delivery tax, bonus, etc.). Must contain exactly one item for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            provider_token (``str``, *optional*):
                Payment provider token, obtained via `@BotFather <https://t.me/botfather>`_. Pass an empty string for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            max_tip_amount (``int``, *optional*):
                The maximum accepted amount for tips in the smallest units of the currency (integer, **not** float/double). For example, for a maximum tip of ``US$ 1.45`` pass ``max_tip_amount = 145``. See the exp parameter in `currencies.json <https://core.telegram.org/bots/payments/currencies.json>`_, it shows the number of digits past the decimal point for each currency (2 for the majority of currencies). Defaults to 0. Not supported for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            suggested_tip_amounts (List of ``int``, *optional*):
                An array of suggested amounts of tips in the smallest units of the currency (integer, **not** float/double). At most 4 suggested tip amounts can be specified. The suggested tip amounts must be positive, passed in a strictly increased order and must not exceed ``max_tip_amount``.

            start_parameter (``str``, *optional*):
                Unique deep-linking parameter. If left empty, **forwarded copies** of the sent message will have a Pay button, allowing multiple users to pay directly from the forwarded message, using the same invoice. If non-empty, forwarded copies of the sent message will have a URL button with a deep link to the bot (instead of a Pay button), with the value used as the start parameter.

            provider_data (``str``, *optional*):
                JSON-serialized data about the invoice, which will be shared with the payment provider. A detailed description of required fields should be provided by the payment provider.

            photo_url (``str``, *optional*):
                URL of the product photo for the invoice. Can be a photo of the goods or a marketing image for a service. People like it better when they see what they are paying for.

            photo_size (``int``, *optional*):
                Photo size in bytes.

            photo_width (``int``, *optional*):
                Photo width.

            photo_height (``int``, *optional*):
                Photo height.

            need_name (``bool``, *optional*):
                Pass True if you require the user's full name to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_phone_number (``bool``, *optional*):
                Pass True if you require the user's phone number to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_email (``bool``, *optional*):
                Pass True if you require the user's email address to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_shipping_address (``bool``, *optional*):
                Pass True if you require the user's shipping address to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            send_phone_number_to_provider (``bool``, *optional*):
                Pass True if the user's phone number should be sent to the provider. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            send_email_to_provider (``bool``, *optional*):
                Pass True if the user's email address should be sent to the provider. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            is_flexible (``bool``, *optional*):
                Pass True if the final price depends on the shipping method. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            message_effect_id (``int`` ``64-bit``, *optional*):
                Unique identifier of the message effect to be added to the message; for private chats only.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            subscription_expiration_date (``int``, *optional*):
                Expiration date of the subscription, in Unix time.
                Currently the only allowed subscription period is 30*24*60*60 (1 month).
                For recurring payments only.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            caption (``str``, *optional*):
                Document caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent invoice message is returned, otherwise, in
            case the server answered with no message, None is returned.
        """
        return await self._client.send_invoice(
            chat_id=self.chat.id,
            title=title,
            description=description,
            payload=payload,
            currency=currency,
            prices=prices,
            message_thread_id=self.message_thread_id,
            provider_token=provider_token,
            max_tip_amount=max_tip_amount,
            suggested_tip_amounts=suggested_tip_amounts,
            start_parameter=start_parameter,
            provider_data=provider_data,
            photo_url=photo_url,
            photo_size=photo_size,
            photo_width=photo_width,
            photo_height=photo_height,
            need_name=need_name,
            need_phone_number=need_phone_number,
            need_email=need_email,
            need_shipping_address=need_shipping_address,
            send_phone_number_to_provider=send_phone_number_to_provider,
            send_email_to_provider=send_email_to_provider,
            is_flexible=is_flexible,
            disable_notification=disable_notification,
            protect_content=protect_content,
            message_effect_id=message_effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            allow_paid_broadcast=allow_paid_broadcast,
            direct_messages_topic_id=self.direct_messages_topic_id,
            suggested_post_parameters=suggested_post_parameters,
            subscription_expiration_date=subscription_expiration_date,
            reply_markup=reply_markup,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
        )

    async def answer_invoice(
        self,
        title: str,
        description: str,
        payload: str | bytes,
        currency: str,
        prices: list[types.LabeledPrice],
        provider_token: str | None = None,
        max_tip_amount: int | None = None,
        suggested_tip_amounts: list[int] | None = None,
        start_parameter: str | None = None,
        provider_data: str | None = None,
        photo_url: str | None = None,
        photo_size: int | None = None,
        photo_width: int | None = None,
        photo_height: int | None = None,
        need_name: bool | None = None,
        need_phone_number: bool | None = None,
        need_email: bool | None = None,
        need_shipping_address: bool | None = None,
        send_phone_number_to_provider: bool | None = None,
        send_email_to_provider: bool | None = None,
        is_flexible: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        message_effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        allow_paid_broadcast: bool | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        subscription_expiration_date: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_invoice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id

        Parameters:
            title (``str``):
                Product name, 1-32 characters.

            description (``str``):
                Product description, 1-255 characters.

            payload (``str`` | ``bytes``):
                Bot-defined invoice payload, 1-128 bytes. This will not be displayed to the user, use for your internal processes.

            currency (``str``):
                Three-letter ISO 4217 currency code, see `more on currencies <https://core.telegram.org/bots/payments#supported-currencies>`_. Pass ``XTR`` for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            prices (List of :obj:`~pyrogram.types.LabeledPrice`):
                Price breakdown, a JSON-serialized list of components (e.g. product price, tax, discount, delivery cost, delivery tax, bonus, etc.). Must contain exactly one item for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            provider_token (``str``, *optional*):
                Payment provider token, obtained via `@BotFather <https://t.me/botfather>`_. Pass an empty string for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            max_tip_amount (``int``, *optional*):
                The maximum accepted amount for tips in the smallest units of the currency (integer, **not** float/double). For example, for a maximum tip of ``US$ 1.45`` pass ``max_tip_amount = 145``. See the exp parameter in `currencies.json <https://core.telegram.org/bots/payments/currencies.json>`_, it shows the number of digits past the decimal point for each currency (2 for the majority of currencies). Defaults to 0. Not supported for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            suggested_tip_amounts (List of ``int``, *optional*):
                An array of suggested amounts of tips in the smallest units of the currency (integer, **not** float/double). At most 4 suggested tip amounts can be specified. The suggested tip amounts must be positive, passed in a strictly increased order and must not exceed ``max_tip_amount``.

            start_parameter (``str``, *optional*):
                Unique deep-linking parameter. If left empty, **forwarded copies** of the sent message will have a Pay button, allowing multiple users to pay directly from the forwarded message, using the same invoice. If non-empty, forwarded copies of the sent message will have a URL button with a deep link to the bot (instead of a Pay button), with the value used as the start parameter.

            provider_data (``str``, *optional*):
                JSON-serialized data about the invoice, which will be shared with the payment provider. A detailed description of required fields should be provided by the payment provider.

            photo_url (``str``, *optional*):
                URL of the product photo for the invoice. Can be a photo of the goods or a marketing image for a service. People like it better when they see what they are paying for.

            photo_size (``int``, *optional*):
                Photo size in bytes.

            photo_width (``int``, *optional*):
                Photo width.

            photo_height (``int``, *optional*):
                Photo height.

            need_name (``bool``, *optional*):
                Pass True if you require the user's full name to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_phone_number (``bool``, *optional*):
                Pass True if you require the user's phone number to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_email (``bool``, *optional*):
                Pass True if you require the user's email address to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            need_shipping_address (``bool``, *optional*):
                Pass True if you require the user's shipping address to complete the order. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            send_phone_number_to_provider (``bool``, *optional*):
                Pass True if the user's phone number should be sent to the provider. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            send_email_to_provider (``bool``, *optional*):
                Pass True if the user's email address should be sent to the provider. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            is_flexible (``bool``, *optional*):
                Pass True if the final price depends on the shipping method. Ignored for payments in `Telegram Stars <https://t.me/BotNews/90>`_.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            message_effect_id (``int`` ``64-bit``, *optional*):
                Unique identifier of the message effect to be added to the message; for private chats only.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            subscription_expiration_date (``int``, *optional*):
                Expiration date of the subscription, in Unix time.
                Currently the only allowed subscription period is 30*24*60*60 (1 month).
                For recurring payments only.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            caption (``str``, *optional*):
                Document caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent invoice message is returned, otherwise, in
            case the server answered with no message, None is returned.
        """
        return await self._client.send_invoice(
            chat_id=self.chat.id,
            title=title,
            description=description,
            payload=payload,
            currency=currency,
            prices=prices,
            message_thread_id=self.message_thread_id,
            provider_token=provider_token,
            max_tip_amount=max_tip_amount,
            suggested_tip_amounts=suggested_tip_amounts,
            start_parameter=start_parameter,
            provider_data=provider_data,
            photo_url=photo_url,
            photo_size=photo_size,
            photo_width=photo_width,
            photo_height=photo_height,
            need_name=need_name,
            need_phone_number=need_phone_number,
            need_email=need_email,
            need_shipping_address=need_shipping_address,
            send_phone_number_to_provider=send_phone_number_to_provider,
            send_email_to_provider=send_email_to_provider,
            is_flexible=is_flexible,
            disable_notification=disable_notification,
            protect_content=protect_content,
            message_effect_id=message_effect_id,
            reply_parameters=reply_parameters,
            allow_paid_broadcast=allow_paid_broadcast,
            direct_messages_topic_id=self.direct_messages_topic_id,
            suggested_post_parameters=suggested_post_parameters,
            subscription_expiration_date=subscription_expiration_date,
            reply_markup=reply_markup,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
        )

    async def reply_location(
        self,
        latitude: float,
        longitude: float,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_location` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            latitude (``float``):
                Latitude of the location.

            longitude (``float``):
                Longitude of the location.

            horizontal_accuracy (``float``, *optional*):
                The radius of uncertainty for the location, measured in meters, 0-1500.

            live_period (``int``, *optional*):
                For live locations, a period for which the location can be updated, in seconds.
                Must be between 60 and 86400 for a temporary live location, 0x7FFFFFFF for permanent live location.

            heading (``int``, *optional*):
                For live locations, a direction in which the user is moving, in degrees.
                Must be between 1 and 360 if specified.

            proximity_alert_radius (``int``, *optional*):
                For live locations, a maximum distance for proximity alerts about approaching another chat member, in meters.
                Must be between 1 and 100000 if specified.
                Can't be enabled in channels and Saved Messages.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_location(
            chat_id=self.chat.id,
            latitude=latitude,
            longitude=longitude,
            horizontal_accuracy=horizontal_accuracy,
            live_period=live_period,
            heading=heading,
            proximity_alert_radius=proximity_alert_radius,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_location(
        self,
        latitude: float,
        longitude: float,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_location` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            latitude (``float``):
                Latitude of the location.

            longitude (``float``):
                Longitude of the location.

            horizontal_accuracy (``float``, *optional*):
                The radius of uncertainty for the location, measured in meters, 0-1500.

            live_period (``int``, *optional*):
                For live locations, a period for which the location can be updated, in seconds.
                Must be between 60 and 86400 for a temporary live location, 0x7FFFFFFF for permanent live location.

            heading (``int``, *optional*):
                For live locations, a direction in which the user is moving, in degrees.
                Must be between 1 and 360 if specified.

            proximity_alert_radius (``int``, *optional*):
                For live locations, a maximum distance for proximity alerts about approaching another chat member, in meters.
                Must be between 1 and 100000 if specified.
                Can't be enabled in channels and Saved Messages.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_location(
            chat_id=self.chat.id,
            latitude=latitude,
            longitude=longitude,
            horizontal_accuracy=horizontal_accuracy,
            live_period=live_period,
            heading=heading,
            proximity_alert_radius=proximity_alert_radius,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_media_group(
        self,
        media: list[types.InputMediaPhoto | types.InputMediaVideo],
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        show_caption_above_media: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
    ) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.send_media_group` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters

        Parameters:
            media (``list``):
                A list containing either :obj:`~pyrogram.types.InputMediaPhoto` or
                :obj:`~pyrogram.types.InputMediaVideo` objects
                describing photos and videos to be sent, must include 2–10 items.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of the sent messages is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_media_group(
            chat_id=self.chat.id,
            media=media,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            effect_id=effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            schedule_date=schedule_date,
            protect_content=protect_content,
            show_caption_above_media=show_caption_above_media,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            business_connection_id=self.business_connection_id,
        )

    async def answer_media_group(
        self,
        media: list[types.InputMediaPhoto | types.InputMediaVideo],
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        show_caption_above_media: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
    ) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.send_media_group` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id

        Parameters:
            media (``list``):
                A list containing either :obj:`~pyrogram.types.InputMediaPhoto` or
                :obj:`~pyrogram.types.InputMediaVideo` objects
                describing photos and videos to be sent, must include 2–10 items.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of the sent messages is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_media_group(
            chat_id=self.chat.id,
            media=media,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            show_caption_above_media=show_caption_above_media,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            business_connection_id=self.business_connection_id,
        )

    async def reply(
        self,
        text: str,
        parse_mode: enums.ParseMode | None = None,
        entities: list[types.MessageEntity] | None = None,
        link_preview_options: types.LinkPreviewOptions | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_message` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            text (``str``):
                Text of the message to be sent.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in message text, which can be specified instead of *parse_mode*.

            link_preview_options (:obj:`~pyrogram.types.LinkPreviewOptions`, *optional*):
                Options used for link preview generation for the message.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_message(
            chat_id=self.chat.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            link_preview_options=link_preview_options,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
        )

    reply_text = reply

    async def answer(
        self,
        text: str,
        parse_mode: enums.ParseMode | None = None,
        entities: list[types.MessageEntity] | None = None,
        link_preview_options: types.LinkPreviewOptions | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_message` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            text (``str``):
                Text of the message to be sent.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in message text, which can be specified instead of *parse_mode*.

            link_preview_options (:obj:`~pyrogram.types.LinkPreviewOptions`, *optional*):
                Options used for link preview generation for the message.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_message(
            chat_id=self.chat.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            link_preview_options=link_preview_options,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
        )

    async def reply_photo(
        self,
        photo: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        view_once: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_photo` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            photo (``str``):
                Photo to send.
                Pass a file_id as string to send a photo that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a photo from the Internet, or
                pass a file path as string to upload a new photo that exists on your local machine.

            caption (``str``, *optional*):
                Photo caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the photo needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            ttl_seconds (``int``, *optional*):
                Self-Destruct Timer.
                If you set a timer, the photo will self-destruct in *ttl_seconds*
                seconds after it was viewed.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the photo will self-destruct after it was viewed.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_photo(
            chat_id=self.chat.id,
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            ttl_seconds=ttl_seconds,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_photo(
        self,
        photo: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        view_once: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_photo` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            photo (``str``):
                Photo to send.
                Pass a file_id as string to send a photo that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a photo from the Internet, or
                pass a file path as string to upload a new photo that exists on your local machine.

            caption (``str``, *optional*):
                Photo caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the photo needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            ttl_seconds (``int``, *optional*):
                Self-Destruct Timer.
                If you set a timer, the photo will self-destruct in *ttl_seconds*
                seconds after it was viewed.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the photo will self-destruct after it was viewed.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_photo(
            chat_id=self.chat.id,
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            ttl_seconds=ttl_seconds,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_live_photo(
        self,
        live_photo: PathType | BinaryIO,
        photo: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        width: int = 0,
        height: int = 0,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        show_caption_above_media: bool | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_live_photo` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            live_photo (``str`` | ``os.PathLike`` | ``BinaryIO``):
                Live photo video to send.
                The video must be no longer than 10 seconds and must not exceed 10 MB in size.
                Pass a file_id as string to send a video that exists on the Telegram servers,
                pass a file path as string to upload a new video that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            photo (``str`` | ``os.PathLike`` | ``BinaryIO``):
                The static photo to send.
                Pass a file_id as string to send a photo that exists on the Telegram servers,
                pass a file path as string to upload a new photo that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            caption (``str``, *optional*):
                Video caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the video needs to be covered with a spoiler animation.

            width (``int``, *optional*):
                Video width.

            height (``int``, *optional*):
                Video height.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_live_photo(
            chat_id=self.chat.id,
            live_photo=live_photo,
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            width=width,
            height=height,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            show_caption_above_media=show_caption_above_media,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_live_photo(
        self,
        live_photo: PathType | BinaryIO,
        photo: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        width: int = 0,
        height: int = 0,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        show_caption_above_media: bool | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_live_photo` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            live_photo (``str`` | ``os.PathLike`` | ``BinaryIO``):
                Live photo video to send.
                The video must be no longer than 10 seconds and must not exceed 10 MB in size.
                Pass a file_id as string to send a video that exists on the Telegram servers,
                pass a file path as string to upload a new video that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            photo (``str`` | ``os.PathLike`` | ``BinaryIO``):
                The static photo to send.
                Pass a file_id as string to send a photo that exists on the Telegram servers,
                pass a file path as string to upload a new photo that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            caption (``str``, *optional*):
                Video caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the video needs to be covered with a spoiler animation.

            width (``int``, *optional*):
                Video width.

            height (``int``, *optional*):
                Video height.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_live_photo(
            chat_id=self.chat.id,
            live_photo=live_photo,
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            width=width,
            height=height,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            show_caption_above_media=show_caption_above_media,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_poll(
        self,
        question: types.FormattedText,
        options: list[str | types.InputPollOption],
        description: types.FormattedText | None = None,
        description_media: types.InputPollMedia | None = None,
        is_anonymous: bool = True,
        type: enums.PollType = enums.PollType.REGULAR,
        allows_multiple_answers: bool | None = None,
        allows_revoting: bool | None = None,
        members_only: bool | None = None,
        country_codes: list[str] | None = None,
        shuffle_options: bool | None = None,
        allow_adding_options: bool | None = None,
        hide_results_until_closes: bool | None = None,
        correct_option_ids: list[int] | None = None,
        explanation: types.FormattedText | None = None,
        explanation_media: types.InputPollMedia | None = None,
        open_period: int | None = None,
        close_date: datetime | timedelta | None = None,
        is_closed: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_poll` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * business_connection_id
        * reply_parameters

        Example:
            .. code-block:: python

                await message.reply_poll("This is a poll", ["A", "B", "C"])

        Parameters:
            question (``str`` | :obj:`~pyrogram.types.FormattedText`):
                Poll question, 1-255 characters (up to 300 characters for bots).
                Only custom emoji entities are allowed to be added and only by Premium users.

            options (List of :obj:`~pyrogram.types.InputPollOption`):
                List of 1-12 answer options, each 1-100 characters.

            description (``str`` | :obj:`~pyrogram.types.FormattedText`, *optional*):
                Description of the poll to be sent, 0-1024 characters after entities parsing.

            description_media (:obj:`~pyrogram.types.InputPollMedia`, *optional*):
                Media attached to the poll.

            is_anonymous (``bool``, *optional*):
                True, if the poll needs to be anonymous.
                Defaults to True.

            type (:obj`~pyrogram.enums.PollType`, *optional*):
                Poll type, :obj:`~pyrogram.enums.PollType.QUIZ` or :obj:`~pyrogram.enums.PollType.REGULAR`.
                Defaults to :obj:`~pyrogram.enums.PollType.REGULAR`.

            allows_multiple_answers (``bool``, *optional*):
                Pass True, if the poll allows multiple answers.
                Defaults to False.

            allows_revoting (``bool``, *optional*):
                Pass True, if the poll allows to change chosen answer options.
                Defaults to False for quizzes and to True for regular polls.

            members_only (``bool``, *optional*):
                Pass True, if voting is limited to users who have been members of the chat where the poll is being sent for more than 24 hours.
                For channel chats only.

            country_codes (List of ``str``, *optional*):
                The list of 0-12 two-letter ISO 3166-1 alpha-2 country codes indicating the countries from which users can vote in the poll.
                For channel chats only.
                If omitted or empty, then users from any country can participate in the poll.

            shuffle_options (``bool``, *optional*):
                Pass True, if the poll options must be shown in random order.

            allow_adding_options (``bool``, *optional*):
                Pass True, if answer options can be added to the poll after creation, not supported for anonymous polls and quizzes.

            hide_results_until_closes (``bool``, *optional*):
                Pass True, if poll results must be shown only after the poll closes.

            correct_option_ids (List of ``int``, *optional*):
                List of monotonically increasing 0-based identifiers of the correct answer options, required for polls in quiz mode.

            explanation (``str`` | :obj:`~pyrogram.types.FormattedText`, *optional*):
                Text that is shown when a user chooses an incorrect answer or taps on the lamp icon in a quiz-style poll, 0-200 characters with at most 2 line feeds after entities parsing.

            explanation_media (:obj:`~pyrogram.types.InputPollMedia`, *optional*):
                Media attached to the explanation.

            open_period (``int``, *optional*):
                Amount of time in seconds the poll will be active after creation, 5-2628000.
                Can't be used together with *close_date*.

            close_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Point in time when the poll will be automatically closed.
                Must be at least 5 and no more than 2628000 seconds in the future.
                Can't be used together with *open_period*.
                A :py:obj:`~datetime.timedelta` is counted from now.

            is_closed (``bool``, *optional*):
                Pass True, if the poll needs to be immediately closed.
                This can be useful for poll preview.
                For bots only.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent poll message is returned, otherwise, in case
            the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_poll(
            chat_id=self.chat.id,
            question=question,
            options=options,
            description=description,
            description_media=description_media,
            message_thread_id=self.message_thread_id,
            business_connection_id=self.business_connection_id,
            is_anonymous=is_anonymous,
            type=type,
            allows_multiple_answers=allows_multiple_answers,
            allows_revoting=allows_revoting,
            members_only=members_only,
            country_codes=country_codes,
            shuffle_options=shuffle_options,
            allow_adding_options=allow_adding_options,
            hide_results_until_closes=hide_results_until_closes,
            correct_option_ids=correct_option_ids,
            explanation=explanation,
            explanation_media=explanation_media,
            open_period=open_period,
            close_date=close_date,
            is_closed=is_closed,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            effect_id=effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_poll(
        self,
        question: types.FormattedText,
        options: list[str | types.InputPollOption],
        description: types.FormattedText | None = None,
        description_media: types.InputPollMedia | None = None,
        is_anonymous: bool = True,
        type: enums.PollType = enums.PollType.REGULAR,
        allows_multiple_answers: bool | None = None,
        allows_revoting: bool | None = None,
        members_only: bool | None = None,
        country_codes: list[str] | None = None,
        shuffle_options: bool | None = None,
        allow_adding_options: bool | None = None,
        hide_results_until_closes: bool | None = None,
        correct_option_ids: list[int] | None = None,
        explanation: types.FormattedText | None = None,
        explanation_media: types.InputPollMedia | None = None,
        open_period: int | None = None,
        close_date: datetime | timedelta | None = None,
        is_closed: bool | None = None,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_poll` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * business_connection_id

        Example:
            .. code-block:: python

                await message.answer_poll("This is a poll", ["A", "B", "C"])

        Parameters:
            question (``str`` | :obj:`~pyrogram.types.FormattedText`):
                Poll question, 1-255 characters (up to 300 characters for bots).
                Only custom emoji entities are allowed to be added and only by Premium users.

            options (List of :obj:`~pyrogram.types.InputPollOption`):
                List of 1-12 answer options, each 1-100 characters.

            description (``str`` | :obj:`~pyrogram.types.FormattedText`, *optional*):
                Description of the poll to be sent, 0-1024 characters after entities parsing.

            description_media (:obj:`~pyrogram.types.InputPollMedia`, *optional*):
                Media attached to the poll.

            is_anonymous (``bool``, *optional*):
                True, if the poll needs to be anonymous.
                Defaults to True.

            type (:obj`~pyrogram.enums.PollType`, *optional*):
                Poll type, :obj:`~pyrogram.enums.PollType.QUIZ` or :obj:`~pyrogram.enums.PollType.REGULAR`.
                Defaults to :obj:`~pyrogram.enums.PollType.REGULAR`.

            allows_multiple_answers (``bool``, *optional*):
                Pass True, if the poll allows multiple answers.
                Defaults to False.

            allows_revoting (``bool``, *optional*):
                Pass True, if the poll allows to change chosen answer options.
                Defaults to False for quizzes and to True for regular polls.

            members_only (``bool``, *optional*):
                Pass True, if voting is limited to users who have been members of the chat where the poll is being sent for more than 24 hours.
                For channel chats only.

            country_codes (List of ``str``, *optional*):
                The list of 0-12 two-letter ISO 3166-1 alpha-2 country codes indicating the countries from which users can vote in the poll.
                For channel chats only.
                If omitted or empty, then users from any country can participate in the poll.

            shuffle_options (``bool``, *optional*):
                Pass True, if the poll options must be shown in random order.

            allow_adding_options (``bool``, *optional*):
                Pass True, if answer options can be added to the poll after creation, not supported for anonymous polls and quizzes.

            hide_results_until_closes (``bool``, *optional*):
                Pass True, if poll results must be shown only after the poll closes.

            correct_option_ids (List of ``int``, *optional*):
                List of monotonically increasing 0-based identifiers of the correct answer options, required for polls in quiz mode.

            explanation (``str`` | :obj:`~pyrogram.types.FormattedText`, *optional*):
                Text that is shown when a user chooses an incorrect answer or taps on the lamp icon in a quiz-style poll, 0-200 characters with at most 2 line feeds after entities parsing.

            explanation_media (:obj:`~pyrogram.types.InputPollMedia`, *optional*):
                Media attached to the explanation.

            open_period (``int``, *optional*):
                Amount of time in seconds the poll will be active after creation, 5-2628000.
                Can't be used together with *close_date*.

            close_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Point in time when the poll will be automatically closed.
                Must be at least 5 and no more than 2628000 seconds in the future.
                Can't be used together with *open_period*.
                A :py:obj:`~datetime.timedelta` is counted from now.

            is_closed (``bool``, *optional*):
                Pass True, if the poll needs to be immediately closed.
                This can be useful for poll preview.
                For bots only.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent poll message is returned, otherwise, in case
            the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_poll(
            chat_id=self.chat.id,
            question=question,
            options=options,
            description=description,
            description_media=description_media,
            message_thread_id=self.message_thread_id,
            business_connection_id=self.business_connection_id,
            is_anonymous=is_anonymous,
            type=type,
            allows_multiple_answers=allows_multiple_answers,
            allows_revoting=allows_revoting,
            members_only=members_only,
            country_codes=country_codes,
            shuffle_options=shuffle_options,
            allow_adding_options=allow_adding_options,
            hide_results_until_closes=hide_results_until_closes,
            correct_option_ids=correct_option_ids,
            explanation=explanation,
            explanation_media=explanation_media,
            open_period=open_period,
            close_date=close_date,
            is_closed=is_closed,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_dice(
        self,
        emoji: str = "🎲",
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_dice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters

        Parameters:
            emoji (``str``, *optional*):
                Emoji on which the dice throw animation is based.
                Currently, must be one of "🎲", "🎯", "🏀", "⚽", "🎳", or "🎰".
                Dice can have values 1-6 for "🎲", "🎯" and "🎳", values 1-5 for "🏀" and "⚽", and
                values 1-64 for "🎰".
                Defaults to "🎲".

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent dice message is returned, otherwise, in case
            the server answered with no message, None is returned.
        """
        return await self._client.send_dice(
            chat_id=self.chat.id,
            emoji=emoji,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            effect_id=effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_dice(
        self,
        emoji: str = "🎲",
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_dice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id

        Parameters:
            emoji (``str``, *optional*):
                Emoji on which the dice throw animation is based.
                Currently, must be one of "🎲", "🎯", "🏀", "⚽", "🎳", or "🎰".
                Dice can have values 1-6 for "🎲", "🎯" and "🎳", values 1-5 for "🏀" and "⚽", and
                values 1-64 for "🎰".
                Defaults to "🎲".

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent dice message is returned, otherwise, in case
            the server answered with no message, None is returned.
        """
        return await self._client.send_dice(
            chat_id=self.chat.id,
            emoji=emoji,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_sticker(
        self,
        sticker: PathType | BinaryIO,
        emoji: str = "",
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_sticker` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            sticker (``str``):
                Sticker to send.
                Pass a file_id as string to send a sticker that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a .webp sticker file from the Internet, or
                pass a file path as string to upload a new sticker that exists on your local machine.

            emoji (``str``, *optional*):
                Emoji associated with this sticker.

            caption (``str``, *optional*):
                Sticker caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_sticker(
            chat_id=self.chat.id,
            sticker=sticker,
            emoji=emoji,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_sticker(
        self,
        sticker: PathType | BinaryIO,
        emoji: str = "",
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_sticker` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            sticker (``str``):
                Sticker to send.
                Pass a file_id as string to send a sticker that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a .webp sticker file from the Internet, or
                pass a file path as string to upload a new sticker that exists on your local machine.

            emoji (``str``, *optional*):
                Emoji associated with this sticker.

            caption (``str``, *optional*):
                Sticker caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_sticker(
            chat_id=self.chat.id,
            sticker=sticker,
            emoji=emoji,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_venue(
        self,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        foursquare_id: str = "",
        foursquare_type: str = "",
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_venue` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            latitude (``float``):
                Latitude of the venue.

            longitude (``float``):
                Longitude of the venue.

            title (``str``):
                Name of the venue.

            address (``str``):
                Address of the venue.

            foursquare_id (``str``, *optional*):
                Foursquare identifier of the venue.

            foursquare_type (``str``, *optional*):
                Foursquare type of the venue, if known.
                (For example, "arts_entertainment/default", "arts_entertainment/aquarium" or "food/icecream".)

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_venue(
            chat_id=self.chat.id,
            latitude=latitude,
            longitude=longitude,
            title=title,
            address=address,
            foursquare_id=foursquare_id,
            foursquare_type=foursquare_type,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_venue(
        self,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        foursquare_id: str = "",
        foursquare_type: str = "",
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_venue` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            latitude (``float``):
                Latitude of the venue.

            longitude (``float``):
                Longitude of the venue.

            title (``str``):
                Name of the venue.

            address (``str``):
                Address of the venue.

            foursquare_id (``str``, *optional*):
                Foursquare identifier of the venue.

            foursquare_type (``str``, *optional*):
                Foursquare type of the venue, if known.
                (For example, "arts_entertainment/default", "arts_entertainment/aquarium" or "food/icecream".)

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_venue(
            chat_id=self.chat.id,
            latitude=latitude,
            longitude=longitude,
            title=title,
            address=address,
            foursquare_id=foursquare_id,
            foursquare_type=foursquare_type,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_video(
        self,
        video: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        ttl_seconds: int | None = None,
        view_once: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        video_start_timestamp: int | None = None,
        video_cover: PathType | BinaryIO | None = None,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        supports_streaming: bool = True,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        no_sound: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_video` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            video (``str``):
                Video to send.
                Pass a file_id as string to send a video that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a video from the Internet, or
                pass a file path as string to upload a new video that exists on your local machine.

            caption (``str``, *optional*):
                Video caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the video needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True to show the video caption above the video.

            ttl_seconds (``int``, *optional*):
                Self-Destruct Timer.
                If you set a timer, the video will self-destruct in *ttl_seconds*
                seconds after it was viewed.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the photo will self-destruct after it was viewed.

            duration (``int``, *optional*):
                Duration of sent video in seconds.

            width (``int``, *optional*):
                Video width.

            height (``int``, *optional*):
                Video height.

            video_start_timestamp (``int``, *optional*):
                Video startpoint, in seconds.

            video_cover (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Video cover.
                Pass a file_id as string to attach a photo that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a photo from the Internet,
                pass a file path as string to upload a new photo that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the video sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the video sent.
                Defaults to file's path basename.

            supports_streaming (``bool``, *optional*):
                Pass True, if the uploaded video is suitable for streaming.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            no_sound (``bool``, *optional*):
                Pass True, if the uploaded video is a video message with no sound.
                Doesn't work for external links.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_video(
            chat_id=self.chat.id,
            video=video,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            ttl_seconds=ttl_seconds,
            view_once=view_once,
            duration=duration,
            width=width,
            height=height,
            video_start_timestamp=video_start_timestamp,
            video_cover=video_cover,
            thumb=thumb,
            file_name=file_name,
            supports_streaming=supports_streaming,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            no_sound=no_sound,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_video(
        self,
        video: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        ttl_seconds: int | None = None,
        view_once: bool | None = None,
        duration: int = 0,
        width: int = 0,
        height: int = 0,
        video_start_timestamp: int | None = None,
        video_cover: PathType | BinaryIO | None = None,
        thumb: PathType | BinaryIO | None = None,
        file_name: str | None = None,
        supports_streaming: bool = True,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        no_sound: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_video` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            video (``str``):
                Video to send.
                Pass a file_id as string to send a video that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a video from the Internet, or
                pass a file path as string to upload a new video that exists on your local machine.

            caption (``str``, *optional*):
                Video caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            has_spoiler (``bool``, *optional*):
                Pass True if the video needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True to show the video caption above the video.

            ttl_seconds (``int``, *optional*):
                Self-Destruct Timer.
                If you set a timer, the video will self-destruct in *ttl_seconds*
                seconds after it was viewed.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the photo will self-destruct after it was viewed.

            duration (``int``, *optional*):
                Duration of sent video in seconds.

            width (``int``, *optional*):
                Video width.

            height (``int``, *optional*):
                Video height.

            video_start_timestamp (``int``, *optional*):
                Video startpoint, in seconds.

            video_cover (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Video cover.
                Pass a file_id as string to attach a photo that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get a photo from the Internet,
                pass a file path as string to upload a new photo that exists on your local machine, or
                pass a binary file-like object with its attribute ".name" set for in-memory uploads.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the video sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            file_name (``str``, *optional*):
                File name of the video sent.
                Defaults to file's path basename.

            supports_streaming (``bool``, *optional*):
                Pass True, if the uploaded video is suitable for streaming.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            no_sound (``bool``, *optional*):
                Pass True, if the uploaded video is a video message with no sound.
                Doesn't work for external links.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_video(
            chat_id=self.chat.id,
            video=video,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            show_caption_above_media=show_caption_above_media,
            ttl_seconds=ttl_seconds,
            view_once=view_once,
            duration=duration,
            width=width,
            height=height,
            video_start_timestamp=video_start_timestamp,
            video_cover=video_cover,
            thumb=thumb,
            file_name=file_name,
            supports_streaming=supports_streaming,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            no_sound=no_sound,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_video_note(
        self,
        video_note: PathType | BinaryIO,
        duration: int = 0,
        length: int = 1,
        thumb: PathType | BinaryIO | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        view_once: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_video_note` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            video_note (``str``):
                Video note to send.
                Pass a file_id as string to send a video note that exists on the Telegram servers, or
                pass a file path as string to upload a new video note that exists on your local machine.
                Sending video notes by a URL is currently unsupported.

            duration (``int``, *optional*):
                Duration of sent video in seconds.

            length (``int``, *optional*):
                Video width and height.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the video sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the video note will self-destruct after it was viewed.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_video_note(
            chat_id=self.chat.id,
            video_note=video_note,
            duration=duration,
            length=length,
            thumb=thumb,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_video_note(
        self,
        video_note: PathType | BinaryIO,
        duration: int = 0,
        length: int = 1,
        thumb: PathType | BinaryIO | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        view_once: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_video_note` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            video_note (``str``):
                Video note to send.
                Pass a file_id as string to send a video note that exists on the Telegram servers, or
                pass a file path as string to upload a new video note that exists on your local machine.
                Sending video notes by a URL is currently unsupported.

            duration (``int``, *optional*):
                Duration of sent video in seconds.

            length (``int``, *optional*):
                Video width and height.

            thumb (``str`` | ``os.PathLike`` | ``BinaryIO``, *optional*):
                Thumbnail of the video sent.
                The thumbnail should be in JPEG format and less than 200 KB in size.
                A thumbnail's width and height should not exceed 320 pixels.
                Thumbnails can't be reused and can be only uploaded as a new file.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the video note will self-destruct after it was viewed.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_video_note(
            chat_id=self.chat.id,
            video_note=video_note,
            duration=duration,
            length=length,
            thumb=thumb,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_voice(
        self,
        voice: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        duration: int = 0,
        waveform: bytes | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        view_once: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_voice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            voice (``str``):
                Audio file to send.
                Pass a file_id as string to send an audio that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an audio from the Internet, or
                pass a file path as string to upload a new audio that exists on your local machine.

            caption (``str``, *optional*):
                Voice message caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            duration (``int``, *optional*):
                Duration of the voice message in seconds.

            waveform (``bytes``, *optional*):
                Waveform representation of the voice message.
                A voice note waveform is a 100-byte array representing frequency levels from 0 to 31.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the voice note will self-destruct after it was listened.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_voice(
            chat_id=self.chat.id,
            voice=voice,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            waveform=waveform,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=ephemeral_message_parameters,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def answer_voice(
        self,
        voice: PathType | BinaryIO,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        duration: int = 0,
        waveform: bytes | None = None,
        disable_notification: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        protect_content: bool | None = None,
        view_once: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_voice` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            voice (``str``):
                Audio file to send.
                Pass a file_id as string to send an audio that exists on the Telegram servers,
                pass an HTTP URL as a string for Telegram to get an audio from the Internet, or
                pass a file path as string to upload a new audio that exists on your local machine.

            caption (``str``, *optional*):
                Voice message caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            duration (``int``, *optional*):
                Duration of the voice message in seconds.

            waveform (``bytes``, *optional*):
                Waveform representation of the voice message.
                A voice note waveform is a 100-byte array representing frequency levels from 0 to 31.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            view_once (``bool``, *optional*):
                Self-Destruct Timer.
                If True, the voice note will self-destruct after it was listened.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            upload is deliberately stopped with :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_voice(
            chat_id=self.chat.id,
            voice=voice,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            waveform=waveform,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            protect_content=protect_content,
            view_once=view_once,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
            progress=progress,
            progress_args=progress_args,
        )

    async def reply_paid_media(
        self,
        stars_amount: int,
        media: list[types.InputMediaPhoto | types.InputMediaVideo],
        caption: str = "",
        payload: str | None = None,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        show_caption_above_media: bool | None = None,
    ) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.send_paid_media` will automatically fill method attributes:

        * chat_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters

        Parameters:
            stars_amount (``int``):
                The number of Telegram Stars that must be paid to buy access to the media.

            media (List of :obj:`~pyrogram.types.InputMediaPhoto`, :obj:`~pyrogram.types.InputMediaVideo`):
                A list describing photos and videos to be sent, must include 1–10 items.

            caption (``str``, *optional*):
                Media caption, 0-1024 characters after entities parsing.

            payload (``str``, *optional*):
                Bot-defined invoice payload, 1-128 bytes. This will not be displayed to the user, use for your internal processes.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of messages is returned.
        """
        return await self._client.send_paid_media(
            chat_id=self.chat.id,
            stars_amount=stars_amount,
            media=media,
            caption=caption,
            payload=payload,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            show_caption_above_media=show_caption_above_media,
            business_connection_id=self.business_connection_id,
        )

    async def answer_paid_media(
        self,
        stars_amount: int,
        media: list[types.InputMediaPhoto | types.InputMediaVideo],
        caption: str = "",
        payload: str | None = None,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        show_caption_above_media: bool | None = None,
    ) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.send_paid_media` will automatically fill method attributes:

        * chat_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters

        Parameters:
            stars_amount (``int``):
                The number of Telegram Stars that must be paid to buy access to the media.

            media (List of :obj:`~pyrogram.types.InputMediaPhoto`, :obj:`~pyrogram.types.InputMediaVideo`):
                A list describing photos and videos to be sent, must include 1–10 items.

            caption (``str``, *optional*):
                Media caption, 0-1024 characters after entities parsing.

            payload (``str``, *optional*):
                Bot-defined invoice payload, 1-128 bytes. This will not be displayed to the user, use for your internal processes.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of messages is returned.
        """
        return await self._client.send_paid_media(
            chat_id=self.chat.id,
            stars_amount=stars_amount,
            media=media,
            caption=caption,
            payload=payload,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            show_caption_above_media=show_caption_above_media,
            business_connection_id=self.business_connection_id,
        )

    async def reply_cached_media(
        self,
        file_id: str,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        has_spoiler: bool | None = None,
        effect_id: int | None = None,
        show_caption_above_media: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_cached_media` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters

        Parameters:
            file_id (``str``):
                Media to send.
                Pass a file_id as string to send a media that exists on the Telegram servers.

            caption (``bool``, *optional*):
                Media caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            has_spoiler (``bool``, *optional*):
                True, if the message media is covered by a spoiler animation.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent media message is returned, otherwise, in
            case the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_cached_media(
            chat_id=self.chat.id,
            file_id=file_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            schedule_date=schedule_date,
            protect_content=protect_content,
            has_spoiler=has_spoiler,
            effect_id=effect_id,
            show_caption_above_media=show_caption_above_media,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
        )

    async def answer_cached_media(
        self,
        file_id: str,
        caption: str = "",
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        has_spoiler: bool | None = None,
        effect_id: int | None = None,
        show_caption_above_media: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_cached_media` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id

        Parameters:
            file_id (``str``):
                Media to send.
                Pass a file_id as string to send a media that exists on the Telegram servers.

            caption (``bool``, *optional*):
                Media caption, 0-1024 characters.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            has_spoiler (``bool``, *optional*):
                True, if the message media is covered by a spoiler animation.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent media message is returned, otherwise, in
            case the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_cached_media(
            chat_id=self.chat.id,
            file_id=file_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            protect_content=protect_content,
            has_spoiler=has_spoiler,
            effect_id=effect_id,
            show_caption_above_media=show_caption_above_media,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            suggested_post_parameters=suggested_post_parameters,
            reply_markup=reply_markup,
        )

    async def get_media_group(self) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.get_media_group` will automatically fill method attributes:

        * chat_id
        * message_id

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of messages of the media group is returned.

        Raises:
            ValueError: In case the passed message id doesn't belong to a media group.
        """
        return await self._client.get_media_group(chat_id=self.chat.id, message_id=self.id)

    async def reply_chat_action(self, action: enums.ChatAction) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.send_chat_action` will automatically fill method attributes:

        * chat_id
        * business_connection_id

        Parameters:
            action (:obj:`~pyrogram.enums.ChatAction`):
                Type of action to broadcast.

        Returns:
            ``bool``: On success, True is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
            ValueError: In case the provided string is not a valid chat action.
        """
        return await self._client.send_chat_action(
            chat_id=self.chat.id, action=action, business_connection_id=self.business_connection_id
        )

    async def reply_inline_bot_result(
        self,
        query_id: int,
        result_id: str,
        disable_notification: bool | None = None,
        paid_message_star_count: int | None = None,
        schedule_date: datetime | timedelta | None = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_inline_bot_result` will automatically fill method attributes:

        * chat_id
        * direct_messages_topic_id
        * message_thread_id
        * reply_parameters

        Parameters:
            query_id (``int``):
                Unique identifier for the answered query.

            result_id (``str``):
                Unique identifier for the result that was chosen.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_inline_bot_result(
            chat_id=self.chat.id,
            query_id=query_id,
            result_id=result_id,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            paid_message_star_count=paid_message_star_count,
            schedule_date=schedule_date,
        )

    async def answer_inline_bot_result(
        self,
        query_id: int,
        result_id: str,
        disable_notification: bool | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        paid_message_star_count: int | None = None,
        schedule_date: datetime | timedelta | None = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_inline_bot_result` will automatically fill method attributes:

        * chat_id
        * direct_messages_topic_id
        * message_thread_id

        Parameters:
            query_id (``int``):
                Unique identifier for the answered query.

            result_id (``str``):
                Unique identifier for the result that was chosen.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_inline_bot_result(
            chat_id=self.chat.id,
            query_id=query_id,
            result_id=result_id,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            direct_messages_topic_id=self.direct_messages_topic_id,
            reply_parameters=reply_parameters,
            paid_message_star_count=paid_message_star_count,
            schedule_date=schedule_date,
        )

    async def reply_checklist(
        self,
        checklist: types.InputChecklist,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        effect_id: int | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_checklist` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * business_connection_id
        * reply_parameters

        Example:
            .. code-block:: python

                await message.reply_checklist("To do", [
                    types.InputChecklistTask(id=1, text="Task 1"),
                    types.InputChecklistTask(id=2, text="Task 2")
                ])

        Parameters:
            checklist (:obj:`~pyrogram.types.InputChecklist`):
                Checklist to send.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_checklist(
            chat_id=self.chat.id,
            checklist=checklist,
            disable_notification=disable_notification,
            protect_content=protect_content,
            message_thread_id=self.message_thread_id,
            effect_id=effect_id,
            reply_parameters=types.ReplyParameters(message_id=self.id),
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            business_connection_id=self.business_connection_id,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def answer_checklist(
        self,
        checklist: types.InputChecklist,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        paid_message_star_count: int | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_checklist` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * business_connection_id

        Example:
            .. code-block:: python

                await message.reply_checklist("To do", [
                    types.InputChecklistTask(id=1, text="Task 1"),
                    types.InputChecklistTask(id=2, text="Task 2")
                ])

        Parameters:
            checklist (:obj:`~pyrogram.types.InputChecklist`):
                Checklist to send.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_checklist(
            chat_id=self.chat.id,
            checklist=checklist,
            disable_notification=disable_notification,
            protect_content=protect_content,
            message_thread_id=self.message_thread_id,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            business_connection_id=self.business_connection_id,
            paid_message_star_count=paid_message_star_count,
            reply_markup=reply_markup,
        )

    async def reply_rich(
        self,
        rich_message: types.InputRichMessage,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        effect_id: int | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_rich_message` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * reply_parameters
        * ephemeral_message_parameters

        Parameters:
            rich_message (:obj:`~pyrogram.types.InputChecklist`):
                The message to be sent.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent text message is returned, otherwise, in case
            the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            reply_parameters = types.ReplyParameters(ephemeral_message_id=self.ephemeral_message_id)
            ephemeral_message_parameters = types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
        else:
            reply_parameters = types.ReplyParameters(message_id=self.id)
            ephemeral_message_parameters = None

        return await self._client.send_rich_message(
            chat_id=self.chat.id,
            rich_message=rich_message,
            direct_messages_topic_id=self.direct_messages_topic_id,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            effect_id=effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            ephemeral_message_parameters=ephemeral_message_parameters,
            reply_markup=reply_markup,
        )

    async def answer_rich(
        self,
        rich_message: types.InputRichMessage,
        disable_notification: bool | None = None,
        protect_content: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        effect_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        suggested_post_parameters: types.SuggestedPostParameters | None = None,
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
        ) = None,
    ) -> Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.send_rich_message` will automatically fill method attributes:

        * chat_id
        * message_thread_id
        * direct_messages_topic_id
        * business_connection_id
        * ephemeral_message_parameters

        Parameters:
            rich_message (:obj:`~pyrogram.types.InputChecklist`):
                The message to be sent.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            effect_id (``int``, *optional*):
                Unique identifier of the message effect.
                For private chats only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            suggested_post_parameters (:obj:`~pyrogram.types.SuggestedPostParameters`, *optional*):
                Information about the suggested post.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent text message is returned, otherwise, in case
            the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.send_rich_message(
            chat_id=self.chat.id,
            rich_message=rich_message,
            direct_messages_topic_id=self.direct_messages_topic_id,
            disable_notification=disable_notification,
            message_thread_id=self.message_thread_id,
            protect_content=protect_content,
            business_connection_id=self.business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            effect_id=effect_id,
            reply_parameters=reply_parameters,
            suggested_post_parameters=suggested_post_parameters,
            ephemeral_message_parameters=types.EphemeralMessageParameters(
                receiver_user_id=self.from_user.id
            )
            if self.ephemeral_message_id
            else None,
            reply_markup=reply_markup,
        )

    async def edit_text(
        self,
        text: str | None = None,
        parse_mode: enums.ParseMode | None = None,
        entities: list[types.MessageEntity] | None = None,
        link_preview_options: types.LinkPreviewOptions | None = None,
        reply_markup: types.InlineKeyboardMarkup | None = None,
        rich_message: types.InputRichMessage | None = None,
    ) -> Message:
        """Shortcut for method :obj:`~pyrogram.Client.edit_message_text` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Example:
            .. code-block:: python

                await message.edit_text("hello")

        Parameters:
            text (``str``, *optional*):
                New text of the message.
                Required if ``rich_message`` isn't specified.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in message text, which can be specified instead of *parse_mode*.

            link_preview_options (:obj:`~pyrogram.types.LinkPreviewOptions`, *optional*):
                Options used for link preview generation for the message.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An InlineKeyboardMarkup object.

            rich_message (:obj:`~pyrogram.types.InputRichMessage`, *optional*):
                New rich content of the message.
                Required if ``text`` isn't specified.

        Returns:
            On success, the edited :obj:`~pyrogram.types.Message` is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.edit_message_text(
            chat_id=self.chat.id,
            message_id=self.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            link_preview_options=link_preview_options,
            business_connection_id=self.business_connection_id,
            reply_markup=reply_markup,
            rich_message=rich_message,
        )

    edit = edit_text

    async def edit_caption(
        self,
        caption: str,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        reply_markup: types.InlineKeyboardMarkup | None = None,
        show_caption_above_media: bool | None = None,
    ) -> Message:
        """Shortcut for method :obj:`~pyrogram.Client.edit_message_caption` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Parameters:
            caption (``str``):
                New caption of the message.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the caption, which can be specified instead of *parse_mode*.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.
                Supported only for animation, photo and video messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An InlineKeyboardMarkup object.

        Returns:
            On success, the edited :obj:`~pyrogram.types.Message` is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.edit_message_caption(
            chat_id=self.chat.id,
            message_id=self.id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            business_connection_id=self.business_connection_id,
            show_caption_above_media=show_caption_above_media,
            reply_markup=reply_markup,
        )

    async def edit_media(
        self, media: types.InputMedia, reply_markup: types.InlineKeyboardMarkup | None = None
    ) -> Message:
        """Shortcut for method :obj:`~pyrogram.Client.edit_message_media` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Example:
            .. code-block:: python

                await message.edit_media(media)

        Parameters:
            media (:obj:`~pyrogram.types.InputMedia`):
                One of the InputMedia objects describing an animation, audio, document, photo or video.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An InlineKeyboardMarkup object.

        Returns:
            On success, the edited :obj:`~pyrogram.types.Message` is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.edit_message_media(
            chat_id=self.chat.id,
            message_id=self.id,
            media=media,
            business_connection_id=self.business_connection_id,
            reply_markup=reply_markup,
        )

    async def edit_checklist(
        self,
        checklist: types.InputChecklist,
        reply_markup: types.InlineKeyboardMarkup | None = None,
    ) -> Message:
        """Shortcut for method :obj:`~pyrogram.Client.edit_message_checklist` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Parameters:
            checklist (:obj:`~pyrogram.types.InputChecklist`):
                New checklist.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An InlineKeyboardMarkup object.

        Returns:
            On success, the edited :obj:`~pyrogram.types.Message` is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.edit_message_checklist(
            chat_id=self.chat.id,
            message_id=self.id,
            checklist=checklist,
            business_connection_id=self.business_connection_id,
            reply_markup=reply_markup,
        )

    async def edit_reply_markup(
        self, reply_markup: types.InlineKeyboardMarkup | None = None
    ) -> Message:
        """Shortcut for method :obj:`~pyrogram.Client.edit_message_reply_markup` will automatically fill method attributes:

        * chat_id
        * message_id

        Parameters:
            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup`, *optional*):
                An InlineKeyboardMarkup object.

        Returns:
            On success, if edited message is sent by the bot, the edited
            :obj:`~pyrogram.types.Message` is returned, otherwise True is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.edit_message_reply_markup(
            chat_id=self.chat.id, message_id=self.id, reply_markup=reply_markup
        )

    async def edit_live_location(
        self,
        latitude: float,
        longitude: float,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
    ) -> Message | None:
        """Use this method to edit live location messages.

        Parameters:
            latitude (``float``):
                Latitude of the location.

            longitude (``float``):
                Longitude of the location.

            horizontal_accuracy (``float``, *optional*):
                The radius of uncertainty for the location, measured in meters, 0-1500.

            live_period (``int``, *optional*):
                New period in seconds during which the location can be updated, starting from the message send date.
                If 0x7FFFFFFF is specified, then the location can be updated forever.
                Otherwise, the new value must not exceed the current ``live_period`` by more than a day,
                and the live location expiration date must remain within the next 90 days.
                If not specified, then ``live_period`` remains unchanged.

            heading (``int``, *optional*):
                For live locations, a direction in which the user is moving, in degrees.
                Must be between 1 and 360 if specified.

            proximity_alert_radius (``int``, *optional*):
                For live locations, a maximum distance for proximity alerts about approaching another chat member, in meters.
                Must be between 1 and 100000 if specified.
                Can't be enabled in channels and Saved Messages.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the edited message is returned,
            otherwise, in case the server answered with no message, None is returned.
        """
        r = await self._client.invoke(
            raw.functions.messages.EditMessage(
                peer=await self._client.resolve_peer(self.chat.id),
                id=self.id,
                media=raw.types.InputMediaGeoLive(
                    geo_point=raw.types.InputGeoPoint(
                        lat=latitude, long=longitude, accuracy_radius=horizontal_accuracy
                    ),
                    heading=heading,
                    period=live_period,
                    proximity_notification_radius=proximity_alert_radius,
                ),
            )
        )

        return next(iter(await utils.parse_messages(client=self._client, messages=r)), None)

    async def stop_live_location(self) -> Message | None:
        """Use this method to stop updating a live location message before live_period expires.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the edited message is returned,
            otherwise, in case the server answered with no message, None is returned.
        """
        r = await self._client.invoke(
            raw.functions.messages.EditMessage(
                peer=await self._client.resolve_peer(self.chat.id),
                id=self.id,
                media=raw.types.InputMediaGeoLive(
                    geo_point=raw.types.InputGeoPointEmpty(), stopped=True
                ),
            )
        )

        return next(iter(await utils.parse_messages(client=self._client, messages=r)), None)

    async def forward(
        self,
        chat_id: int | str,
        message_thread_id: int | None = None,
        disable_notification: bool | None = None,
        hide_sender_name: bool | None = None,
        hide_captions: bool | None = None,
        schedule_date: datetime | timedelta | None = None,
        repeat_period: int | None = None,
        allow_paid_broadcast: bool | None = None,
        video_start_timestamp: int | None = None,
        paid_message_star_count: int | None = None,
    ) -> types.Message | list[types.Message] | None:
        """Shortcut for method :obj:`~pyrogram.Client.forward_messages` will automatically fill method attributes:

        * from_chat_id
        * message_id

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            message_thread_id (``int``, *optional*):
                Unique identifier of a message thread to which the message belongs.
                For supergroups only.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            repeat_period (``int``, *optional*):
                Period after which the message will be sent again in seconds.

            hide_sender_name (``bool``, *optional*):
                If True, the original author of the message will not be shown.

            hide_captions (``bool``, *optional*):
                If True, the original media captions will be removed.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            video_start_timestamp (``int``, *optional*):
                Video startpoint, in seconds.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

        Returns:
            :obj:`~pyrogram.types.Message` | List of :obj:`~pyrogram.types.Message` | ``None``: On success, the
            forwarded messages are returned, otherwise, in case the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        # A message the server delivered always names its chat; without one there is
        #  nowhere to forward from.
        if self.chat is None or self.chat.id is None:
            raise ValueError("This message has no chat to forward from")

        return await self._client.forward_messages(
            chat_id=chat_id,
            from_chat_id=self.chat.id,
            message_ids=self.id,
            message_thread_id=message_thread_id,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            repeat_period=repeat_period,
            hide_sender_name=hide_sender_name,
            hide_captions=hide_captions,
            allow_paid_broadcast=allow_paid_broadcast,
            video_start_timestamp=video_start_timestamp,
            paid_message_star_count=paid_message_star_count,
        )

    async def copy(
        self,
        chat_id: int | str,
        caption: str | None = None,
        parse_mode: enums.ParseMode | None = None,
        caption_entities: list[types.MessageEntity] | None = None,
        disable_notification: bool | None = None,
        message_thread_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        protect_content: bool | None = None,
        has_spoiler: bool | None = None,
        show_caption_above_media: bool | None = None,
        business_connection_id: str | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
        # `object` (the class, not an instance) is the sentinel for "not specified",
        #  distinct from None, which means "remove the reply markup": so the parameter
        #  type has to include it alongside the real markup types.
        reply_markup: (
            types.InlineKeyboardMarkup
            | types.ReplyKeyboardMarkup
            | types.ReplyKeyboardRemove
            | types.ForceReply
            | None
            | type[object]
        ) = object,
        reply_to_chat_id: int | str | None = None,
        reply_to_message_id: int | None = None,
        quote_text: str | None = None,
        quote_entities: list[types.MessageEntity] | None = None,
    ) -> types.Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.copy_message` will automatically fill method attributes:

        * from_chat_id
        * message_id

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            caption (``str``, *optional*):
                New caption for media, 0-1024 characters after entities parsing.
                If not specified, the original caption is kept.
                Pass "" (empty string) to remove the caption.

            parse_mode (:obj:`~pyrogram.enums.ParseMode`, *optional*):
                By default, texts are parsed using both Markdown and HTML styles.
                You can combine both syntaxes together.

            caption_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the new caption, which can be specified instead of *parse_mode*.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            message_thread_id (``int``, *optional*):
                Unique identifier for the target message thread (topic) of the forum.
                For supergroups only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            protect_content (``bool``, *optional*):
                Protects the contents of the sent message from forwarding and saving.

            has_spoiler (``bool``, *optional*):
                Pass True if the media needs to be covered with a spoiler animation.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            business_connection_id (``str``, *optional*):
                Unique identifier of the business connection on behalf of which the message will be sent.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

            reply_markup (:obj:`~pyrogram.types.InlineKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardMarkup` | :obj:`~pyrogram.types.ReplyKeyboardRemove` | :obj:`~pyrogram.types.ForceReply`, *optional*):
                Additional interface options. An object for an inline keyboard, custom reply keyboard,
                instructions to remove reply keyboard or to force a reply from the user.
                If not specified, the original reply markup is kept.
                Pass None to remove the reply markup.

            reply_to_chat_id (``int`` | ``str``, *optional*):
                Unique identifier (int) or username (str) of the chat holding the message that is replied to.
                This parameter is deprecated and should not be used.
                Use `reply_parameters` instead.

            reply_to_message_id (``int``, *optional*):
                If the message is a reply, ID of the original message.
                This parameter is deprecated and should not be used.
                Use `reply_parameters` instead.

            quote_text (``str``, *optional*):
                Text of the quoted part of the message that is replied to.
                This parameter is deprecated and should not be used.
                Use `reply_parameters` instead.

            quote_entities (List of :obj:`~pyrogram.types.MessageEntity`, *optional*):
                List of special entities that appear in the quote, which can be specified instead of *parse_mode*.
                This parameter is deprecated and should not be used.
                Use `reply_parameters` instead.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the copied message is returned, otherwise, in case
            no message was sent, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.service:
            log.warning(
                "Service messages cannot be copied. chat_id: %s, message_id: %s",
                self.chat.id,
                self.id,
            )
        elif self.game and not await self._client.storage.is_bot():
            log.warning(
                "Users cannot send messages with Game media type. chat_id: %s, message_id: %s",
                self.chat.id,
                self.id,
            )
        elif self.empty:
            log.warning("Empty messages cannot be copied.")
        elif self.text:
            return await self._client.send_message(
                chat_id,
                text=self.text,
                entities=self.entities,
                parse_mode=enums.ParseMode.DISABLED,
                link_preview_options=types.LinkPreviewOptions(is_disabled=not self.web_page),
                disable_notification=disable_notification,
                message_thread_id=message_thread_id,
                reply_parameters=reply_parameters,
                reply_to_chat_id=reply_to_chat_id,
                reply_to_message_id=reply_to_message_id,
                quote_text=quote_text,
                quote_entities=quote_entities,
                schedule_date=schedule_date,
                protect_content=protect_content,
                business_connection_id=business_connection_id,
                allow_paid_broadcast=allow_paid_broadcast,
                paid_message_star_count=paid_message_star_count,
                reply_markup=self.reply_markup if reply_markup is object else reply_markup,
            )
        elif self.media:
            send_media = partial(
                self._client.send_cached_media,
                chat_id=chat_id,
                disable_notification=disable_notification,
                message_thread_id=message_thread_id,
                reply_parameters=reply_parameters,
                reply_to_message_id=reply_to_message_id,
                reply_to_chat_id=reply_to_chat_id,
                quote_text=quote_text,
                quote_entities=quote_entities,
                schedule_date=schedule_date,
                protect_content=protect_content,
                has_spoiler=self.has_media_spoiler if has_spoiler is None else has_spoiler,
                show_caption_above_media=self.show_caption_above_media
                if show_caption_above_media is None
                else show_caption_above_media,
                business_connection_id=business_connection_id,
                allow_paid_broadcast=allow_paid_broadcast,
                paid_message_star_count=paid_message_star_count,
                reply_markup=self.reply_markup if reply_markup is object else reply_markup,
            )

            if self.photo:
                file_id = self.photo.file_id
            elif self.audio:
                file_id = self.audio.file_id
            elif self.document:
                file_id = self.document.file_id
            elif self.video:
                file_id = self.video.file_id
            elif self.animation:
                file_id = self.animation.file_id
            elif self.voice:
                file_id = self.voice.file_id
            elif self.sticker:
                file_id = self.sticker.file_id
            elif self.video_note:
                file_id = self.video_note.file_id
            elif self.contact:
                return await self._client.send_contact(
                    chat_id,
                    phone_number=self.contact.phone_number,
                    first_name=self.contact.first_name,
                    last_name=self.contact.last_name,
                    vcard=self.contact.vcard,
                    disable_notification=disable_notification,
                    reply_parameters=reply_parameters,
                    message_thread_id=message_thread_id,
                    schedule_date=schedule_date,
                    allow_paid_broadcast=allow_paid_broadcast,
                    paid_message_star_count=paid_message_star_count,
                    business_connection_id=business_connection_id,
                )
            elif self.location:
                return await self._client.send_location(
                    chat_id,
                    latitude=self.location.latitude,
                    longitude=self.location.longitude,
                    disable_notification=disable_notification,
                    message_thread_id=message_thread_id,
                    reply_parameters=reply_parameters,
                    schedule_date=schedule_date,
                    allow_paid_broadcast=allow_paid_broadcast,
                    paid_message_star_count=paid_message_star_count,
                    business_connection_id=business_connection_id,
                )
            elif self.venue:
                return await self._client.send_venue(
                    chat_id,
                    latitude=self.venue.location.latitude,
                    longitude=self.venue.location.longitude,
                    title=self.venue.title,
                    address=self.venue.address,
                    foursquare_id=self.venue.foursquare_id,
                    foursquare_type=self.venue.foursquare_type,
                    disable_notification=disable_notification,
                    message_thread_id=message_thread_id,
                    reply_parameters=reply_parameters,
                    schedule_date=schedule_date,
                    allow_paid_broadcast=allow_paid_broadcast,
                    paid_message_star_count=paid_message_star_count,
                    business_connection_id=business_connection_id,
                )
            elif self.poll:
                if self.poll.type == enums.PollType.QUIZ and not self.poll.correct_option_ids:
                    raise ValueError(
                        "You can copy quiz polls which are closed or were sent (not forwarded) by the bot or to the private chat with the bot."
                    )

                return await self._client.send_poll(
                    chat_id,
                    question=self.poll.question,
                    options=[types.InputPollOption(text=opt.text) for opt in self.poll.options],
                    message_thread_id=message_thread_id,
                    business_connection_id=business_connection_id,
                    is_anonymous=self.poll.is_anonymous,
                    type=self.poll.type,
                    allows_multiple_answers=self.poll.allows_multiple_answers,
                    allows_revoting=self.poll.allows_revoting,
                    correct_option_ids=self.poll.correct_option_ids,
                    explanation=self.poll.explanation,
                    open_period=self.poll.open_period,
                    description=self.poll.description,
                    disable_notification=disable_notification,
                    reply_parameters=reply_parameters,
                    schedule_date=schedule_date,
                    allow_paid_broadcast=allow_paid_broadcast,
                    paid_message_star_count=paid_message_star_count,
                )
            elif self.game:
                return await self._client.send_game(
                    chat_id,
                    game_short_name=self.game.short_name,
                    disable_notification=disable_notification,
                    allow_paid_broadcast=allow_paid_broadcast,
                    message_thread_id=message_thread_id,
                )
            else:
                raise ValueError("Unknown media type")

            if caption is None:
                caption = self.caption or ""
                caption_entities = self.caption_entities

            return await send_media(
                file_id=file_id,
                caption=caption,
                parse_mode=parse_mode,
                caption_entities=caption_entities,
                message_thread_id=message_thread_id,
            )
        else:
            raise ValueError("Can't copy this message")

    async def copy_media_group(
        self,
        chat_id: int | str,
        captions: list[str] | str | None = None,
        has_spoilers: list[bool] | bool | None = None,
        disable_notification: bool | None = None,
        message_thread_id: int | None = None,
        reply_parameters: types.ReplyParameters | None = None,
        schedule_date: datetime | timedelta | None = None,
        show_caption_above_media: bool | None = None,
        allow_paid_broadcast: bool | None = None,
        paid_message_star_count: int | None = None,
    ) -> list[types.Message]:
        """Shortcut for method :obj:`~pyrogram.Client.copy_media_group` will automatically fill method attributes:

        * from_chat_id
        * message_id

        Parameters:
            chat_id (``int`` | ``str``):
                Unique identifier (int) or username (str) of the target chat.
                For your personal cloud (Saved Messages) you can simply use "me" or "self".
                For a contact that exists in your Telegram address book you can use his phone number (str).

            captions (``str`` | List of ``str`` , *optional*):
                New caption for media, 0-1024 characters after entities parsing for each media.
                If not specified, the original caption is kept.
                Pass "" (empty string) to remove the caption.

                If a ``str`` is passed, it becomes a caption only for the first media.
                If a list of ``str`` passed, each element becomes caption for each media element.
                You can pass ``None`` in list to keep the original caption.

            has_spoilers (List of ``bool`` | ``bool``, *optional*):
                Pass True if the media needs to be covered with a spoiler animation.
                Pass a list of booleans to cover each medium of the group separately.

            disable_notification (``bool``, *optional*):
                Sends the message silently.
                Users will receive a notification with no sound.

            message_thread_id (``int``, *optional*):
                Unique identifier for the target message thread (topic) of the forum.
                For supergroups only.

            reply_parameters (:obj:`~pyrogram.types.ReplyParameters`, *optional*):
                Describes reply parameters for the message that is being sent.

            schedule_date (:py:obj:`~datetime.datetime` | :py:obj:`~datetime.timedelta`, *optional*):
                Date when the message will be automatically sent.
                A :py:obj:`~datetime.timedelta` is counted from now.

            show_caption_above_media (``bool``, *optional*):
                Pass True, if the caption must be shown above the message media.

            allow_paid_broadcast (``bool``, *optional*):
                If True, you will be allowed to send up to 1000 messages per second.
                Ignoring broadcasting limits for a fee of 0.1 Telegram Stars per message.
                The relevant Stars will be withdrawn from the bot's balance.
                For bots only.

            paid_message_star_count (``int``, *optional*):
                The number of Telegram Stars the user agreed to pay to send the messages.

        Returns:
            List of :obj:`~pyrogram.types.Message`: On success, a list of copied messages is returned.
        """
        return await self._client.copy_media_group(
            chat_id=chat_id,
            from_chat_id=self.chat.id,
            message_id=self.id,
            captions=captions,
            has_spoilers=has_spoilers,
            disable_notification=disable_notification,
            message_thread_id=message_thread_id,
            reply_parameters=reply_parameters,
            schedule_date=schedule_date,
            show_caption_above_media=show_caption_above_media,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
        )

    async def delete(self, revoke: bool = True) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.delete_messages` and :obj:`~pyrogram.Client.delete_ephemeral_message` will automatically fill method attributes:

        * chat_id
        * message_ids
        * ephemeral_message_id
        * receiver_user_id

        Parameters:
            revoke (``bool``, *optional*):
                Deletes messages on both parts.
                This is only for private cloud chats and normal groups, messages on
                channels and supergroups are always revoked (i.e.: deleted for everyone).
                Defaults to True.

        Returns:
            ``bool``: True on success, False otherwise.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        if self.ephemeral_message_id:
            r = await self._client.delete_ephemeral_message(
                chat_id=self.chat.id,
                receiver_user_id=self.from_user.id,
                ephemeral_message_id=self.ephemeral_message_id,
            )
        else:
            r = await self._client.delete_messages(
                chat_id=self.chat.id, message_ids=self.id, revoke=revoke
            )

        return bool(r)

    async def click(
        self,
        x: int | str = 0,
        y: int | None = None,
        quote: bool | None = None,
        timeout: int = 10,
        password: str | None = None,
    ) -> str | types.Chat | raw.base.messages.BotCallbackAnswer | None:
        """Bound method *click* of :obj:`~pyrogram.types.Message`.

        Use as a shortcut for clicking a button attached to the message instead of:

        - Clicking inline buttons:

        .. code-block:: python

            await client.request_callback_answer(
                chat_id=message.chat.id,
                message_id=message.id,
                callback_data=message.reply_markup[i][j].callback_data
            )

        - Clicking normal buttons:

        .. code-block:: python

            await client.send_message(
                chat_id=message.chat.id,
                text=message.reply_markup[i][j].text
            )

        Example:
            This method can be used in three different ways:

            1.  Pass one integer argument only (e.g.: ``.click(2)``, to click a button at index 2).
                Buttons are counted left to right, starting from the top.

            2.  Pass two integer arguments (e.g.: ``.click(1, 0)``, to click a button at position (1, 0)).
                The origin (0, 0) is top-left.

            3.  Pass one string argument only (e.g.: ``.click("Settings")``, to click a button by using its label).
                Only the first matching button will be pressed.

        Parameters:
            x (``int`` | ``str``, *optional*):
                Used as integer index, integer abscissa (in pair with y) or as string label.
                Defaults to 0 (first button).

            y (``int``, *optional*):
                Used as ordinate only (in pair with x).

            quote (``bool``, *optional*):
                Useful for normal buttons only, where pressing it will result in a new message sent.
                If ``True``, the message will be sent as a reply to this message.

            timeout (``int``, *optional*):
                Timeout in seconds.

            password (``str``, *optional*):
                When clicking certain buttons (such as BotFather's confirmation button to transfer ownership), if your account has 2FA enabled, you need to provide your account's password.
                The 2-step verification password for the current user. Only applicable, if the :obj:`~pyrogram.types.InlineKeyboardButton` contains ``requires_password``.

        Returns:
            -   The result of :meth:`~pyrogram.Client.request_callback_answer` in case of inline callback button clicks.
            -   ``None`` in case of normal button clicks: the label is sent with :meth:`~pyrogram.types.Message.reply` or
                :meth:`~pyrogram.types.Message.answer`, whose result is not passed on.
            -   A string in case the inline button is a URL, a *switch_inline_query*,
                *switch_inline_query_current_chat* or a *copy_text* button.
            -   A string URL with the user details, in case of a WebApp button.
            -   A :obj:`~pyrogram.types.Chat` object in case of a ``KeyboardButtonUserProfile`` button.

        Raises:
            RPCError: In case of a Telegram RPC error.
            ValueError: In case the provided index or position is out of range or the button label was not found.
            TimeoutError: In case, after clicking an inline button, the bot fails to answer within the timeout.
        """

        if isinstance(self.reply_markup, types.ReplyKeyboardMarkup):
            keyboard = self.reply_markup.keyboard
            is_inline = False
        elif isinstance(self.reply_markup, types.InlineKeyboardMarkup):
            keyboard = self.reply_markup.inline_keyboard
            is_inline = True
        else:
            raise ValueError("The message doesn't contain any keyboard")

        if isinstance(x, int) and y is None:
            try:
                button = [button for row in keyboard for button in row][x]
            except IndexError as e:
                raise ValueError(f"The button at index {x} doesn't exist") from e
        elif isinstance(x, int) and isinstance(y, int):
            try:
                button = keyboard[y][x]
            except IndexError as e:
                raise ValueError(f"The button at position ({x}, {y}) doesn't exist") from e
        elif isinstance(x, str) and y is None:
            label = x.encode("utf-16", "surrogatepass").decode("utf-16")

            try:
                button = next(button for row in keyboard for button in row if label == button.text)
            except StopIteration as e:
                raise ValueError(f"The button with label '{x}' doesn't exist") from e
        else:
            raise ValueError("Invalid arguments")

        if is_inline:
            if button.callback_data:
                return await self._client.request_callback_answer(
                    chat_id=self.chat.id,
                    message_id=self.id,
                    callback_data=button.callback_data,
                    timeout=timeout,
                )
            elif button.requires_password:
                if password is None:
                    raise ValueError("This button requires a password")

                return await self._client.request_callback_answer(
                    chat_id=self.chat.id,
                    message_id=self.id,
                    callback_data=button.callback_data,
                    password=password,
                    timeout=timeout,
                )
            elif button.url:
                return button.url
            elif button.web_app:
                web_app = button.web_app

                bot_peer_id = (
                    (self.via_bot and self.via_bot.id)
                    or (self.from_user and self.from_user.is_bot and self.from_user.id)
                    or None
                )

                if not bot_peer_id:
                    raise ValueError("This button requires a bot as the sender")

                return await self._client.open_web_app(
                    chat_id=self.chat.id,
                    bot_user_id=bot_peer_id,
                    url=web_app.url,
                    message_thread_id=self.message_thread_id,
                    direct_messages_topic_id=self.direct_messages_topic_id,
                )
            elif button.user_id:
                return await self._client.get_chat(button.user_id, force_full=False)
            elif button.switch_inline_query:
                return button.switch_inline_query
            elif button.switch_inline_query_current_chat:
                return button.switch_inline_query_current_chat
            elif button.copy_text:
                return button.copy_text.text
            else:
                raise ValueError("This button is not supported yet")
        elif quote:
            await self.reply(text=button)
        else:
            await self.answer(text=button)

    async def react(
        self, emoji: int | str | list[int | str] | None = None, big: bool = False
    ) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.send_reaction` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Example:
            .. code-block:: python

                await message.react(emoji="🔥")

        Parameters:
            emoji (``int`` | ``str`` | List of ``int`` | ``str``, *optional*):
                Reaction emoji.
                Pass None as emoji (default) to retract the reaction.
                Pass list of int or str to react multiple emojis.

            big (``bool``, *optional*):
                Pass True to show a bigger and longer reaction.
                Defaults to False.

        Returns:
            ``bool``: On success, True is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """

        return await self._client.send_reaction(
            chat_id=self.chat.id,
            message_id=self.id,
            emoji=emoji,
            big=big,
            business_connection_id=self.business_connection_id,
        )

    async def retract_vote(
        self,
    ) -> types.Poll:
        """Shortcut for method :obj:`~pyrogram.Client.retract_vote` will automatically fill method attributes:

        * chat_id
        * message_id

        Returns:
            :obj:`~pyrogram.types.Poll`: On success, the poll with the retracted vote is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """

        return await self._client.retract_vote(chat_id=self.chat.id, message_id=self.id)

    @overload
    async def download(
        self,
        file_name: PathType = "",
        in_memory: Literal[False] = False,
        block: Literal[True] = True,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> str | list[str] | None: ...

    @overload
    async def download(
        self,
        file_name: PathType = "",
        in_memory: Literal[True] = True,
        block: Literal[True] = True,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> BytesIO | list[BytesIO] | None: ...

    @overload
    async def download(
        self,
        file_name: PathType = "",
        *,
        in_memory: bool = False,
        block: Literal[False],
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> None: ...

    @overload
    async def download(
        self,
        file_name: PathType,
        in_memory: bool,
        block: Literal[False],
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> None: ...

    @overload
    async def download(
        self,
        file_name: PathType = "",
        in_memory: bool = False,
        block: bool = True,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> str | BytesIO | list[str] | list[BytesIO] | None: ...

    async def download(
        self,
        file_name: PathType = "",
        in_memory: bool = False,
        block: bool = True,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> str | BytesIO | list[str] | list[BytesIO] | None:
        """Shortcut for method :obj:`~pyrogram.Client.download_media` will automatically fill method attributes:

        * message

        Parameters:
            file_name (``str`` | ``os.PathLike``, *optional*):
                A custom *file_name* to be used instead of the one provided by Telegram.
                By default, all files are downloaded in the *downloads* folder in your working directory.
                You can also specify a path for downloading files in a custom location: paths that end with "/"
                are considered directories. All non-existent folders will be created automatically.

            in_memory (``bool``, *optional*):
                Pass True to download the media in-memory.
                A binary file-like object with its attribute ".name" set will be returned.
                Defaults to False.

            block (``bool``, *optional*):
                Blocks the code execution until the file has been downloaded.
                Defaults to True.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            ``str`` | ``BytesIO`` | ``list[str]`` | ``list[BytesIO]`` | ``None``: On success, the absolute path of the
            downloaded file is returned. In case ``in_memory=True``, a binary file-like object with its attribute
            ".name" set is returned. If the message contains multiple media (purchased paid media), a list of paths or
            binary file-like objects is returned. In case the download was deliberately stopped with
            :meth:`~pyrogram.Client.stop_transmission`, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
            ``ValueError``: If the message doesn't contain any downloadable media
            IncompleteDownload: if fewer bytes arrive than the media is known to have. No partial file is kept.
        """
        return await self._client.download_media(
            message=self,
            file_name=file_name,
            in_memory=in_memory,
            block=block,
            progress=progress,
            progress_args=progress_args,
        )

    async def vote(self, option: int | list[int]) -> types.Poll:
        """Shortcut for method :obj:`~pyrogram.Client.vote_poll` will automatically fill method attributes:

        * chat_id
        * message_id

        Parameters:
            option (``int`` | List of ``int``):
                Index or list of indexes (for multiple answers) of the poll option(s) you want to vote for (0 to 11).

        Returns:
            :obj:`~pyrogram.types.Poll`: On success, the poll with the chosen option is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """

        return await self._client.vote_poll(
            chat_id=self.chat.id, message_id=self.id, options=option
        )

    async def pin(
        self, disable_notification: bool = False, both_sides: bool = False
    ) -> types.Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.pin_chat_message` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Parameters:
            disable_notification (``bool``, *optional*):
                Pass True, if it is not necessary to send a notification to all chat members about the new pinned
                message. Notifications are always disabled in channels.

            both_sides (``bool``, *optional*):
                Pass True to pin the message for both sides (you and recipient).
                Applicable to private chats only. Defaults to False.

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the service message is returned, otherwise, in case
            the server answered with no message, None is returned.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.pin_chat_message(
            chat_id=self.chat.id,
            message_id=self.id,
            disable_notification=disable_notification,
            both_sides=both_sides,
            business_connection_id=self.business_connection_id,
        )

    async def unpin(self) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.unpin_chat_message` will automatically fill method attributes:

        * chat_id
        * message_id
        * business_connection_id

        Returns:
            True on success.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.unpin_chat_message(
            chat_id=self.chat.id,
            message_id=self.id,
            business_connection_id=self.business_connection_id,
        )

    async def read(self) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.read_chat_history` will automatically fill method attributes:

        * chat_id
        * max_id

        Returns:
            True on success.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.read_chat_history(chat_id=self.chat.id, max_id=self.id)

    async def view(self) -> bool:
        """Shortcut for method :obj:`~pyrogram.Client.view_messages` will automatically fill method attributes:

        * chat_id
        * message_id

        Returns:
            True on success.

        Raises:
            RPCError: In case of a Telegram RPC error.
        """
        return await self._client.view_messages(chat_id=self.chat.id, message_id=self.id)

    async def pay(self) -> types.PaymentResult:
        """Bound method *pay* of :obj:`~pyrogram.types.Message`.

        Use as a shortcut for:

        .. code-block:: python

            invoice = types.InputInvoiceMessage(
                    chat_id=chat_id,
                    message_id=123
                )

            form = await app.get_payment_form(invoice)

            await app.send_payment_form(
                payment_form_id=form.id,
                input_invoice=invoice
            )

        Example:
            .. code-block:: python

                await message.pay()

        Returns:
            :obj:`~pyrogram.types.PaymentResult`: On success, the payment result is returned.
        """
        invoice = types.InputInvoiceMessage(chat_id=self.chat.id, message_id=self.id)

        form = await self._client.get_payment_form(invoice)

        return await self._client.send_payment_form(payment_form_id=form.id, input_invoice=invoice)

    async def accept_gift_purchase_offer(self) -> types.Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.process_gift_purchase_offer` will automatically fill method attributes:

        * message_id

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.
        """
        return await self._client.process_gift_purchase_offer(message_id=self.id, accept=True)

    async def reject_gift_purchase_offer(self) -> types.Message | None:
        """Shortcut for method :obj:`~pyrogram.Client.process_gift_purchase_offer` will automatically fill method attributes:

        * message_id

        Returns:
            :obj:`~pyrogram.types.Message` | ``None``: On success, the sent message is returned, otherwise, in case the
            server answered with no message, None is returned.
        """
        return await self._client.process_gift_purchase_offer(message_id=self.id, accept=False)

    async def summarize(self, translate_to_language_code: str | None = None) -> types.FormattedText:
        """Shortcut for method :obj:`~pyrogram.Client.summarize_message` will automatically fill method attributes:

        * chat_id
        * message_id
        * translate_to_language_code

        Parameters:
            translate_to_language_code (``str``, *optional*):
                Language code of the language to which the message is translated.
                Must be one of "af", "sq", "am", "ar", "hy", "az", "eu", "be", "bn", "bs", "bg", "ca", "ceb", "zh-CN", "zh", "zh-Hans", "zh-TW", "zh-Hant", "co", "hr", "cs", "da", "nl", "en", "eo", "et",
                "fi", "fr", "fy", "gl", "ka", "de", "el", "gu", "ht", "ha", "haw", "he", "iw", "hi", "hmn", "hu", "is", "ig", "id", "in", "ga", "it", "ja", "jv", "kn", "kk", "km", "rw", "ko",
                "ku", "ky", "lo", "la", "lv", "lt", "lb", "mk", "mg", "ms", "ml", "mt", "mi", "mr", "mn", "my", "ne", "no", "ny", "or", "ps", "fa", "pl", "pt", "pa", "ro", "ru", "sm", "gd", "sr",
                "st", "sn", "sd", "si", "sk", "sl", "so", "es", "su", "sw", "sv", "tl", "tg", "ta", "tt", "te", "th", "tr", "tk", "uk", "ur", "ug", "uz", "vi", "cy", "xh", "yi", "ji", "yo", "zu"
                Defaults to the client's language code.

        Returns:
            :obj:`~pyrogram.types.FormattedText`: On success, information about the summarized text is returned.

        Raises:
            ValueError: In case of this message can't be summarized.
        """
        if not self.summary_language_code:
            raise ValueError("This message can't be summarized.")

        if translate_to_language_code is None:
            translate_to_language_code = self._client.lang_code

        return await self._client.summarize_message(
            chat_id=self.chat.id,
            message_id=self.id,
            translate_to_language_code=translate_to_language_code,
        )
