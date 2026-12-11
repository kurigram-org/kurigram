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

from .answer_callback_query import AnswerCallbackQuery
from .answer_chat_join_request_query import AnswerChatJoinRequestQuery
from .answer_guest_query import AnswerGuestQuery
from .answer_inline_query import AnswerInlineQuery
from .answer_pre_checkout_query import AnswerPreCheckoutQuery
from .answer_shipping_query import AnswerShippingQuery
from .answer_web_app_query import AnswerWebAppQuery
from .answer_widget_query import AnswerWidgetQuery
from .check_bot_username import CheckBotUsername
from .create_bot import CreateBot
from .create_invoice_link import CreateInvoiceLink
from .delete_bot_commands import DeleteBotCommands
from .delete_ephemeral_message import DeleteEphemeralMessage
from .edit_ephemeral_message_caption import EditEphemeralMessageCaption
from .edit_ephemeral_message_media import EditEphemeralMessageMedia
from .edit_ephemeral_message_reply_markup import EditEphemeralMessageReplyMarkup
from .edit_ephemeral_message_text import EditEphemeralMessageText
from .edit_user_star_subscription import EditUserStarSubscription
from .get_bot_commands import GetBotCommands
from .get_bot_default_privileges import GetBotDefaultPrivileges
from .get_bot_info_description import GetBotInfoDescription
from .get_bot_info_short_description import GetBotInfoShortDescription
from .get_bot_name import GetBotName
from .get_chat_menu_button import GetChatMenuButton
from .get_game_high_scores import GetGameHighScores
from .get_inline_bot_results import GetInlineBotResults
from .get_managed_bot_access_settings import GetManagedBotAccessSettings
from .get_managed_bot_token import GetManagedBotToken
from .get_owned_bots import GetOwnedBots
from .refund_star_payment import RefundStarPayment
from .replace_managed_bot_token import ReplaceManagedBotToken
from .request_callback_answer import RequestCallbackAnswer
from .send_chat_join_request_web_app import SendChatJoinRequestWebApp
from .send_game import SendGame
from .send_inline_bot_result import SendInlineBotResult
from .send_invoice import SendInvoice
from .set_bot_commands import SetBotCommands
from .set_bot_default_privileges import SetBotDefaultPrivileges
from .set_bot_info_description import SetBotInfoDescription
from .set_bot_info_short_description import SetBotInfoShortDescription
from .set_bot_name import SetBotName
from .set_chat_menu_button import SetChatMenuButton
from .set_game_score import SetGameScore
from .set_managed_bot_access_settings import SetManagedBotAccessSettings
from .set_my_settings import SetMySettings
from .edit_bot_profile_widget_data import EditBotProfileWidgetData
from .edit_bot_profile_widget_chat_data import EditBotProfileWidgetChatData
from .get_bot_profile_widget_query_answer import GetBotProfileWidgetQueryAnswer
from .get_bot_profile_widget_public_data import GetBotProfileWidgetPublicData


class Bots(
    AnswerCallbackQuery,
    AnswerChatJoinRequestQuery,
    AnswerGuestQuery,
    AnswerInlineQuery,
    AnswerPreCheckoutQuery,
    AnswerShippingQuery,
    AnswerWidgetQuery,
    CreateInvoiceLink,
    GetInlineBotResults,
    GetManagedBotAccessSettings,
    GetOwnedBots,
    RefundStarPayment,
    RequestCallbackAnswer,
    SendChatJoinRequestWebApp,
    SendInlineBotResult,
    SendInvoice,
    SendGame,
    SetGameScore,
    GetGameHighScores,
    SetBotCommands,
    GetBotCommands,
    DeleteBotCommands,
    DeleteEphemeralMessage,
    EditEphemeralMessageCaption,
    EditEphemeralMessageMedia,
    EditEphemeralMessageReplyMarkup,
    EditEphemeralMessageText,
    EditUserStarSubscription,
    SetBotDefaultPrivileges,
    SetBotInfoDescription,
    SetBotInfoShortDescription,
    SetBotName,
    GetBotDefaultPrivileges,
    GetBotInfoDescription,
    GetBotInfoShortDescription,
    GetBotName,
    GetManagedBotToken,
    ReplaceManagedBotToken,
    SetChatMenuButton,
    GetChatMenuButton,
    AnswerWebAppQuery,
    CheckBotUsername,
    CreateBot,
    SetManagedBotAccessSettings,
    SetMySettings,
    EditBotProfileWidgetData,
    EditBotProfileWidgetChatData,
    GetBotProfileWidgetQueryAnswer,
    GetBotProfileWidgetPublicData,
):
    pass
