"""The update dispatcher: handler groups and propagation as in Pyrogram."""

from __future__ import annotations

import asyncio
import inspect
import logging
from typing import TYPE_CHECKING, Any

from .errors import ContinuePropagation, StopPropagation, Unauthorized
from .handlers import (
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
    GuestMessageHandler,
    Handler,
    InlineQueryHandler,
    ManagedBotHandler,
    MessageHandler,
    MessageReactionCountUpdatedHandler,
    MessageReactionUpdatedHandler,
    PollAnswerHandler,
    PollHandler,
    PreCheckoutQueryHandler,
    ProfileWidgetQueryHandler,
    PurchasedPaidMediaHandler,
    RawUpdateHandler,
    RemovedChatBoostHandler,
    SharedWidgetQueryHandler,
    ShippingQueryHandler,
    StealthModeHandler,
    StoppedMessageGenerationHandler,
    StoriesReadHandler,
    StoryHandler,
    StoryReactionHandler,
    SubscriptionHandler,
    UserStatusHandler,
    WidgetQueryHandler,
)
from .types import (
    BotSubscriptionUpdated,
    BusinessConnection,
    BusinessMessagesDeleted,
    CallbackQuery,
    Chat,
    ChatBoostRemoved,
    ChatBoostUpdated,
    ChatJoinRequest,
    ChatMemberUpdated,
    ChosenInlineResult,
    InlineQuery,
    ManagedBotUpdated,
    Message,
    MessageGenerationStopped,
    MessageReactionCountUpdated,
    MessageReactionUpdated,
    PaidMediaPurchased,
    Poll,
    PollAnswer,
    PreCheckoutQuery,
    ProfileWidgetQuery,
    SharedWidgetQuery,
    ShippingQuery,
    StealthMode,
    StoriesRead,
    Story,
    StoryReactionUpdated,
    User,
    WidgetQuery,
)
from .utils import timestamp_to_datetime

if TYPE_CHECKING:
    from .client import Client

log = logging.getLogger(__name__)

# Backoff bounds (seconds) while the native update stream keeps failing.
_PUMP_RETRY_MIN = 1.0
_PUMP_RETRY_MAX = 30.0


def _read_tl(data: bytes) -> Any:
    """A serialized TL object (constructor id first) as its raw class."""
    from . import raw as tl

    return tl.read_object(int.from_bytes(data[:4], "little"), data[4:])


def _raw_update_args(envelope: dict) -> tuple[Any, dict[int, Any], dict[int, Any]]:
    """What a raw handler gets after the client, as in Pyrogram: the raw TL
    update and the users and chats it arrived with, keyed by their bare
    ids."""
    update = _read_tl(envelope["raw"])
    users = [_read_tl(data) for data in envelope.get("users") or ()]
    chats = [_read_tl(data) for data in envelope.get("chats") or ()]
    return update, {user.id: user for user in users}, {chat.id: chat for chat in chats}


def _deleted_messages(client: Client, data: dict) -> list[Message]:
    """Deleted ids as Pyrogram reports them: id-only Messages, with the
    channel as their chat (no chat outside channels, where ids are
    account-wide)."""
    chat_id = data.get("chat_id")
    chat = {"id": chat_id, "type": "channel"} if chat_id is not None else None
    return [
        Message._from_dict(client, {"id": message_id, "chat": chat})
        for message_id in data["message_ids"]
    ]


def _join_request(client: Client, data: dict) -> ChatJoinRequest:
    from .types import ChatInviteLink

    chat = Chat._from_dict(data["chat"]) or Chat()
    return ChatJoinRequest(
        chat=chat._bind(client),
        from_user=User._parse(client, data["from_user"]) or User(),
        date=timestamp_to_datetime(data.get("date")),
        bio=data.get("bio"),
        invite_link=ChatInviteLink(**data["invite_link"]) if data.get("invite_link") else None,
        query_id=data.get("query_id"),
        client=client,
    )


async def _business_message(client: Client, raw: dict) -> Message:
    """A business account's message with the one it replies to, when the
    update carries it. Neither is cached nor fetched: their ids live in the
    business account's chats, not in the bot's own."""

    async def build(data: dict) -> Message:
        message = Message._from_dict(client, data)
        if message.sticker is not None:
            await message.sticker._resolve_set_name(client)
        return message

    message = await build(raw["message"])
    if raw.get("reply_to_message"):
        message.reply_to_message = await build(raw["reply_to_message"])
    return message


async def _business_callback_query(client: Client, raw: dict) -> CallbackQuery:
    """A press of a button on a business account's message: the query, with
    that message (and the one it replies to) from the update itself."""
    query = CallbackQuery._from_dict(client, raw["callback_query"])
    query._message = await _business_message(client, raw)
    return query


async def _guest_message(client: Client, raw: dict) -> Message:
    """A message that summoned the bot in a chat it is not a member of, with
    the message it replies to from the ones the update references. Neither
    is cached nor fetched: they live in a chat the bot can't read."""
    message = Message._from_dict(client, raw["message"])
    replied = message.reply_to_message_id
    for reference in raw.get("reference_messages") or ():
        if replied is not None and reference.get("id") == replied:
            message.reply_to_message = Message._from_dict(client, reference)
    return message


class Dispatcher:
    def __init__(self, client: Client) -> None:
        self.client = client
        # Created in `start()`: on Python 3.9 a queue binds to the event loop
        # current at construction, which `Client.run()`'s `asyncio.run`
        # replaces.
        self.updates_queue: asyncio.Queue[dict | None] | None = None
        self.groups: dict[int, list[Handler]] = {}  # group id -> [Handler], sorted by id
        self.worker_tasks: list[asyncio.Task] = []
        self.pump_task: asyncio.Task | None = None

    # -- handler registry -----------------------------------------------------

    def add_handler(self, handler: Any, group: int = 0) -> None:
        if group not in self.groups:
            self.groups[group] = []
            self.groups = dict(sorted(self.groups.items()))
        self.groups[group].append(handler)

    def remove_handler(self, handler: Any, group: int = 0) -> None:
        if group not in self.groups:
            raise ValueError(f"Group {group} does not exist. Handler was not removed.")
        self.groups[group].remove(handler)

    @property
    def wants_raw(self) -> bool:
        """Whether a raw handler is registered, so fetched envelopes must
        carry the raw TL; without one the core skips serializing it."""
        return any(
            isinstance(handler, RawUpdateHandler)
            for group in self.groups.values()
            for handler in group
        )

    # -- lifecycle -------------------------------------------------------------

    async def start(self) -> None:
        if self.client.no_updates:
            return
        queue: asyncio.Queue[dict | None] = asyncio.Queue()
        self.updates_queue = queue
        self.worker_tasks = [
            asyncio.create_task(self._worker(queue), name=f"OxigramHandler{i}")
            for i in range(self.client.workers)
        ]
        self.pump_task = asyncio.create_task(self._pump(queue))

    async def stop(self) -> None:
        """Stop workers. The client must have requested native stop first, so
        the pump exits on its own (next_updates returns None)."""
        if self.pump_task is not None:
            await asyncio.gather(self.pump_task, return_exceptions=True)
            self.pump_task = None

        if self.worker_tasks and self.updates_queue is not None:
            for _ in self.worker_tasks:
                self.updates_queue.put_nowait(None)
            await asyncio.gather(*self.worker_tasks, return_exceptions=True)
            self.worker_tasks.clear()

    # -- update pump ------------------------------------------------------------

    async def _pump(self, queue: asyncio.Queue[dict | None]) -> None:
        """Pull update envelopes from the native core into the queue.

        Exits when the native stream is stopped (`next_updates` returns
        `None`), after the queue has been fully processed. A failing stream
        is logged and retried with backoff; an unauthorized session (the
        key was revoked) cannot recover, so pumping stops.
        """
        delay = _PUMP_RETRY_MIN
        while True:
            try:
                updates = await self.client._fetch_updates()
            except Unauthorized:
                log.critical("Session is no longer authorized; updates stopped", exc_info=True)
                break
            except Exception:
                log.exception("Fetching updates failed; retrying in %.0fs", delay)
                await asyncio.sleep(delay)
                delay = min(delay * 2, _PUMP_RETRY_MAX)
                continue
            delay = _PUMP_RETRY_MIN
            if updates is None:
                break
            for raw in updates:
                queue.put_nowait(raw)

        await queue.join()

    # -- workers ---------------------------------------------------------------

    async def _worker(self, queue: asyncio.Queue[dict | None]) -> None:
        while True:
            packet = await queue.get()
            try:
                if packet is None:
                    return
                await self._process(packet)
            except StopPropagation:
                pass
            except Exception as e:
                log.exception(e)
            finally:
                queue.task_done()

    async def _process(self, raw: dict) -> None:
        client = self.client

        parsed_update, handler_type = await self._parse(client, raw)
        raw_args: tuple[Any, ...] | None = None

        for group in self.groups.values():
            for handler in group:
                args: tuple[Any, ...] | None = None

                if handler_type is not None and isinstance(handler, handler_type):
                    try:
                        if await handler.check(client, parsed_update):
                            args = (parsed_update,)
                    except Exception as e:
                        log.exception(e)
                        continue

                elif isinstance(handler, RawUpdateHandler):
                    # Fetched before any raw handler was registered: the
                    # envelope carries no raw TL to hand over.
                    if "raw" not in raw:
                        continue
                    if raw_args is None:
                        raw_args = _raw_update_args(raw)
                    args = raw_args

                if args is None:
                    continue

                try:
                    if inspect.iscoroutinefunction(handler.callback):
                        await handler.callback(client, *args)
                    else:
                        await client._require_loop().run_in_executor(
                            client.executor, handler.callback, client, *args
                        )
                except StopPropagation:
                    return
                except ContinuePropagation:
                    continue
                except Exception as e:
                    log.exception(e)

                break

    @staticmethod
    async def _parse(client: Client, raw: dict) -> tuple[Any, type | None]:
        """(parsed update, handler class) or (None, None) for unhandled types.

        Messages go through `Message._parse` with ``replies=1``, so reply
        headers resolve to `reply_to_message`."""
        update_type = raw.get("type")
        if update_type == "new_message":
            return await Message._parse(client, raw["message"]), MessageHandler
        if update_type == "edited_message":
            return await Message._parse(client, raw["message"]), EditedMessageHandler
        if update_type == "callback_query" and raw.get("callback_query"):
            query = CallbackQuery._from_dict(client, raw["callback_query"])
            await query._fetch_message()
            return query, CallbackQueryHandler
        # Ephemeral messages (past Pyrogram 2.0.106) reach the message and
        # callback query handlers, as the Bot API delivers them; a shim's
        # client keeps getting them as raw updates only.
        if update_type in ("ephemeral_message", "edited_ephemeral_message"):
            if client._legacy:
                return None, None
            handler = MessageHandler if update_type == "ephemeral_message" else EditedMessageHandler
            return await Message._parse(client, raw["message"]), handler
        if update_type == "ephemeral_callback_query":
            if client._legacy:
                return None, None
            query = CallbackQuery._from_dict(client, raw["callback_query"])
            query._message = await Message._parse(client, raw["message"])
            return query, CallbackQueryHandler
        if update_type == "business_callback_query":
            # past Pyrogram 2.0.106, which left these to raw handlers: a
            # shim's client keeps it that way
            if client._legacy:
                return None, None
            return await _business_callback_query(client, raw), CallbackQueryHandler
        if update_type == "inline_query":
            return InlineQuery._from_dict(client, raw["inline_query"]), InlineQueryHandler
        if update_type == "chosen_inline_result":
            result = ChosenInlineResult._parse(client, raw["chosen_inline_result"])
            return result, ChosenInlineResultHandler
        if update_type == "deleted_messages":
            return _deleted_messages(client, raw["deleted_messages"]), DeletedMessagesHandler
        if update_type == "user_status":
            return User._parse(client, raw["user"]), UserStatusHandler
        if update_type == "poll":
            return Poll._from_dict(raw["poll"]), PollHandler
        if update_type == "chat_member_updated":
            updated = ChatMemberUpdated._parse(client, raw["chat_member_updated"])
            return updated, ChatMemberUpdatedHandler
        if update_type == "chat_join_request":
            return _join_request(client, raw["chat_join_request"]), ChatJoinRequestHandler
        # past Pyrogram 2.0.106: no handler of a shim's client takes these
        if update_type == "message_reaction":
            reaction = MessageReactionUpdated._parse(client, raw["message_reaction"])
            return reaction, MessageReactionUpdatedHandler
        if update_type == "message_reaction_count":
            counts = MessageReactionCountUpdated._parse(client, raw["message_reaction_count"])
            return counts, MessageReactionCountUpdatedHandler
        if update_type == "business_connection":
            connection = BusinessConnection._parse(client, raw["business_connection"])
            return connection, BusinessConnectionHandler
        if update_type == "business_message":
            return await _business_message(client, raw), BusinessMessageHandler
        if update_type == "edited_business_message":
            return await _business_message(client, raw), EditedBusinessMessageHandler
        if update_type == "deleted_business_messages":
            deleted = BusinessMessagesDeleted._parse(client, raw["deleted_business_messages"])
            return deleted, DeletedBusinessMessagesHandler
        if update_type == "guest_message":
            return await _guest_message(client, raw), GuestMessageHandler
        if update_type == "chat_boost":
            return ChatBoostUpdated._parse(client, raw["chat_boost"]), ChatBoostHandler
        if update_type == "removed_chat_boost":
            removed = ChatBoostRemoved._parse(client, raw["removed_chat_boost"])
            return removed, RemovedChatBoostHandler
        if update_type == "widget_query":
            return WidgetQuery._parse(client, raw["widget_query"]), WidgetQueryHandler
        if update_type == "shared_widget_query":
            shared = SharedWidgetQuery._parse(client, raw["shared_widget_query"])
            return shared, SharedWidgetQueryHandler
        if update_type == "profile_widget_query":
            profile = ProfileWidgetQuery._parse(client, raw["profile_widget_query"])
            return profile, ProfileWidgetQueryHandler
        if update_type == "pre_checkout_query":
            checkout = PreCheckoutQuery._parse(client, raw["pre_checkout_query"])
            return checkout, PreCheckoutQueryHandler
        if update_type == "shipping_query":
            return ShippingQuery._parse(client, raw["shipping_query"]), ShippingQueryHandler
        if update_type == "purchased_paid_media":
            purchase = PaidMediaPurchased._parse(client, raw["purchased_paid_media"])
            return purchase, PurchasedPaidMediaHandler
        if update_type == "poll_answer":
            return PollAnswer._parse(client, raw["poll_answer"]), PollAnswerHandler
        if update_type == "managed_bot":
            return ManagedBotUpdated._parse(client, raw["managed_bot"]), ManagedBotHandler
        if update_type == "subscription":
            subscription = BotSubscriptionUpdated._parse(client, raw["subscription"])
            return subscription, SubscriptionHandler
        if update_type == "stopped_message_generation":
            stopped = MessageGenerationStopped._parse(client, raw["stopped_message_generation"])
            return stopped, StoppedMessageGenerationHandler
        if update_type == "story":
            return Story._parse(client, raw["story"]), StoryHandler
        if update_type == "stories_read":
            return StoriesRead._parse(client, raw["stories_read"]), StoriesReadHandler
        if update_type == "story_reaction":
            story_reaction = StoryReactionUpdated._parse(client, raw["story_reaction"])
            return story_reaction, StoryReactionHandler
        if update_type == "stealth_mode":
            return StealthMode._parse(raw["stealth_mode"]), StealthModeHandler
        return None, None
