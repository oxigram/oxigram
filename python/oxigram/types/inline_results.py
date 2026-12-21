"""Inline query results and the message content they send.

Each result writes itself as one descriptor the native core turns into the
wire's ``InputBotInlineResult*``::

    {"kind": "result" | "photo" | "document", "id", "type", "title",
     "description", "url", "thumb", "content", "file_id", "send_message"}

``thumb``/``content`` are web documents (``{"url", "mime_type",
"attributes"}``) Telegram fetches itself; ``file_id`` names stored media for
the cached results. ``send_message`` is what picking the result sends: the
media with a caption (``"auto"``), text, a location, a venue or a contact,
each with its own inline keyboard.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from .object import Object

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode
    from .inline_keyboard import InlineKeyboardMarkup, WebAppInfo
    from .input_rich_message import InputRichMessage
    from .message_entity import MessageEntity
    from .payment_queries import LabeledPrice


def _web_document(url: str, mime_type: str | None, *attributes: dict[str, Any]) -> dict[str, Any]:
    return {"url": url, "mime_type": mime_type or "", "attributes": list(attributes)}


def _image_size(width: int | None, height: int | None) -> dict[str, Any]:
    return {"kind": "image_size", "w": width or 0, "h": height or 0}


async def _markup(
    client: Client, reply_markup: InlineKeyboardMarkup | None
) -> dict[str, Any] | None:
    return await client._reply_markup(reply_markup)


def _venue(
    latitude: float,
    longitude: float,
    title: str,
    address: str,
    foursquare_id: str | None,
    foursquare_type: str | None,
    google_place_id: str | None,
    google_place_type: str | None,
) -> dict[str, Any]:
    """A venue message; the Foursquare fields win over the Google ones."""
    if foursquare_id or foursquare_type:
        provider = "foursquare"
    elif google_place_id or google_place_type:
        provider = "google"
    else:
        provider = ""
    return {
        "kind": "venue",
        "latitude": latitude,
        "longitude": longitude,
        "title": title,
        "address": address,
        "provider": provider,
        "venue_id": foursquare_id or google_place_id or "",
        "venue_type": foursquare_type or google_place_type or "",
    }


class InputMessageContent(Object):
    """The content of the message an inline result sends, in place of its own.

    The base of :class:`InputTextMessageContent`,
    :class:`InputLocationMessageContent`, :class:`InputVenueMessageContent`,
    :class:`InputContactMessageContent`, :class:`InputInvoiceMessageContent`,
    :class:`InputRichMessageContent`, :class:`InputWidgetMessageContent` and
    :class:`InputSharedWidgetMessageContent`; pass one as an inline result's
    ``input_message_content``.
    """

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        raise NotImplementedError


class InputTextMessageContent(InputMessageContent):
    """A text message for an inline result to send.

    Pass it as an inline result's ``input_message_content``.

    Attributes:
        message_text (str): The message text.
        parse_mode (ParseMode): How to parse ``message_text``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        entities (list[MessageEntity]): Formatting entities to send with
            ``message_text``, instead of parsing it. ``message_text`` is then
            sent verbatim.
        disable_web_page_preview (bool): Send no link preview.
    """

    def __init__(
        self,
        message_text: str,
        parse_mode: ParseMode | None = None,
        entities: list[MessageEntity] | None = None,
        disable_web_page_preview: bool | None = None,
    ) -> None:
        self.message_text = message_text
        self.parse_mode = parse_mode
        self.entities = entities
        self.disable_web_page_preview = disable_web_page_preview

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        text, entities = await client._parse_text_entities(
            self.message_text, self.parse_mode, self.entities
        )
        return {
            "kind": "text",
            "message": text,
            "entities": entities,
            "no_webpage": bool(self.disable_web_page_preview),
            "reply_markup": await _markup(client, reply_markup),
        }


class InputLocationMessageContent(InputMessageContent):
    """A location for an inline result to send, a live one with
    ``live_period``.

    Pass it as an inline result's ``input_message_content``. New in oxigram,
    past Pyrogram 2.0.106.

    Attributes:
        latitude (float): The latitude, in degrees.
        longitude (float): The longitude, in degrees.
        horizontal_accuracy (float): How far off the point may be, in meters,
            up to 1500.
        live_period (int): For a live location, how many seconds it keeps
            updating: 60 to 86400, or ``0x7FFFFFFF`` for as long as it is
            not stopped.
        heading (int): For a live location, the direction the user is moving,
            in degrees, 1 to 360.
        proximity_alert_radius (int): For a live location, the distance in
            meters at which the chat is alerted that another member came
            close, up to 100000.
    """

    def __init__(
        self,
        latitude: float,
        longitude: float,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
    ) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.horizontal_accuracy = horizontal_accuracy
        self.live_period = live_period
        self.heading = heading
        self.proximity_alert_radius = proximity_alert_radius

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        accuracy = self.horizontal_accuracy
        return {
            "kind": "geo",
            "latitude": self.latitude,
            "longitude": self.longitude,
            "accuracy_radius": round(accuracy) if accuracy is not None else None,
            "heading": self.heading,
            "period": self.live_period,
            "proximity_notification_radius": self.proximity_alert_radius,
            "reply_markup": await _markup(client, reply_markup),
        }


class InputVenueMessageContent(InputMessageContent):
    """A venue for an inline result to send: a named place on the map,
    optionally a Foursquare or Google Places one.

    Pass it as an inline result's ``input_message_content``. Give either the
    Foursquare fields or the Google ones: when both are given, the
    Foursquare ones are sent. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        latitude (float): The venue's latitude, in degrees.
        longitude (float): The venue's longitude, in degrees.
        title (str): The venue's name.
        address (str): The venue's address.
        foursquare_id (str): The venue's Foursquare id.
        foursquare_type (str): The venue's Foursquare type, such as
            ``"arts_entertainment/default"`` or ``"food/icecream"``.
        google_place_id (str): The venue's Google Places id.
        google_place_type (str): The venue's Google Places type.
    """

    def __init__(
        self,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        google_place_id: str | None = None,
        google_place_type: str | None = None,
    ) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.title = title
        self.address = address
        self.foursquare_id = foursquare_id
        self.foursquare_type = foursquare_type
        self.google_place_id = google_place_id
        self.google_place_type = google_place_type

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        venue = _venue(
            self.latitude,
            self.longitude,
            self.title,
            self.address,
            self.foursquare_id,
            self.foursquare_type,
            self.google_place_id,
            self.google_place_type,
        )
        return {**venue, "reply_markup": await _markup(client, reply_markup)}


class InputContactMessageContent(InputMessageContent):
    """A contact for an inline result to send.

    Pass it as an inline result's ``input_message_content``. New in oxigram,
    past Pyrogram 2.0.106.

    Attributes:
        phone_number (str): The contact's phone number.
        first_name (str): The contact's first name.
        last_name (str): The contact's last name.
        vcard (str): More data about the contact, as a vCard, up to 2048
            bytes.
    """

    def __init__(
        self,
        phone_number: str,
        first_name: str,
        last_name: str | None = None,
        vcard: str | None = None,
    ) -> None:
        self.phone_number = phone_number
        self.first_name = first_name
        self.last_name = last_name
        self.vcard = vcard

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        return {
            "kind": "contact",
            "phone_number": self.phone_number,
            "first_name": self.first_name,
            "last_name": self.last_name or "",
            "vcard": self.vcard or "",
            "reply_markup": await _markup(client, reply_markup),
        }


class InputRichMessageContent(InputMessageContent):
    """A rich message for an inline result to send (see
    :meth:`Client.send_rich_message`).

    Pass it as an inline result's ``input_message_content``, for an inline
    query, a guest query or a Web App query. Its media can't be files to
    upload: give it by an HTTP(S) URL in the Markdown or HTML. New in
    oxigram, past Pyrogram 2.0.106.

    Attributes:
        rich_message (InputRichMessage): The message.
    """

    def __init__(self, rich_message: InputRichMessage) -> None:
        self.rich_message = rich_message

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        native, media = await client._rich_message(self.rich_message)
        if media:
            raise ValueError(
                "an inline result's rich message can't carry files: "
                "use HTTP(S) URLs in its Markdown or HTML"
            )
        return {
            "kind": "rich",
            "rich_message": native,
            "reply_markup": await _markup(client, reply_markup),
        }


class InputWidgetMessageContent(InputMessageContent):
    """A message with an HTML widget for an inline result to send (see
    :meth:`Client.send_widget`).

    Pass it as an inline result's ``input_message_content``. For now,
    widgets can't be sent from inline results in the production
    environment. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        html (str): The widget's HTML code, 1-32768 bytes, which must not
            exceed 4096 bytes when compressed by zlib at its highest level.
        width (int): The widget's width, in logical pixels; the bubble's
            whole width when ``None``.
        height (int): The widget's height, in logical pixels; not fixed when
            ``None``.
        public_data (str): The data the widget shows wherever it is shown,
            0-1024 bytes.
        chat_data (str): The data of the widget in the sent message, 0-1024
            bytes.
        caption (str): The widget's caption, 0-1024 characters after entities
            parsing.
        parse_mode (ParseMode): How to parse ``caption``; the client's default
            parse mode unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it.
        show_caption_above_media (bool): Show the caption above the widget.
        allow_queries (bool): Let the widget send queries to the bot.
        is_shared (bool): Make the widget a shared one. Each message sent from
            the result creates its own shared widget, whose id the bot learns
            only from the ``widget_id`` of the queries it sends.
    """

    def __init__(
        self,
        html: str,
        *,
        width: int | None = None,
        height: int | None = None,
        public_data: str | None = None,
        chat_data: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        show_caption_above_media: bool | None = None,
        allow_queries: bool | None = None,
        is_shared: bool | None = None,
    ) -> None:
        self.html = html
        self.width = width
        self.height = height
        self.public_data = public_data
        self.chat_data = chat_data
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.allow_queries = allow_queries
        self.is_shared = is_shared

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        text, entities = await client._parse_text_entities(
            self.caption or "", self.parse_mode, self.caption_entities
        )
        return {
            "kind": "widget",
            "html": self.html,
            "width": self.width,
            "height": self.height,
            "public_data": self.public_data,
            "chat_data": self.chat_data,
            "allow_queries": bool(self.allow_queries),
            "is_shared": bool(self.is_shared),
            "message": text,
            "entities": entities,
            "invert_media": bool(self.show_caption_above_media),
            "reply_markup": await _markup(client, reply_markup),
        }


class InputSharedWidgetMessageContent(InputMessageContent):
    """A message with a shared HTML widget the bot created, for an inline
    result to send (see :meth:`Client.send_shared_widget`).

    Pass it as an inline result's ``input_message_content``. For now,
    widgets can't be sent from inline results in the production
    environment. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        widget_id (str): The id of the shared widget
            (:attr:`~oxigram.types.Widget.id`).
        chat_data (str): The data of the widget in the sent message, 0-1024
            bytes.
        caption (str): The widget's caption, 0-1024 characters after entities
            parsing.
        parse_mode (ParseMode): How to parse ``caption``; the client's default
            parse mode unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it.
        show_caption_above_media (bool): Show the caption above the widget.
    """

    def __init__(
        self,
        widget_id: str,
        *,
        chat_data: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        show_caption_above_media: bool | None = None,
    ) -> None:
        self.widget_id = widget_id
        self.chat_data = chat_data
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        text, entities = await client._parse_text_entities(
            self.caption or "", self.parse_mode, self.caption_entities
        )
        return {
            "kind": "widget",
            "widget_id": int(self.widget_id),
            "chat_data": self.chat_data,
            "message": text,
            "entities": entities,
            "invert_media": bool(self.show_caption_above_media),
            "reply_markup": await _markup(client, reply_markup),
        }


class InputInvoiceMessageContent(InputMessageContent):
    """An invoice for an inline result to send.

    Pass it as an inline result's ``input_message_content``. An invoice in
    Telegram Stars has the currency ``"XTR"``, a single price and no
    ``provider_token``. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        title (str): The product's name, 1 to 32 characters.
        description (str): The product's description, 1 to 255 characters.
        payload (str | bytes): Data of your own, 1 to 128 bytes, that the
            payment updates carry back to the bot; users never see it.
        currency (str): The three-letter ISO 4217 code of the currency, or
            ``"XTR"`` for Telegram Stars.
        prices (list[LabeledPrice]): The price, in portions such as the
            product, a tax or a discount.
        provider_token (str): The payment provider's token, from @BotFather.
            ``None`` for an invoice in Telegram Stars.
        max_tip_amount (int): The largest tip the user may add, in the
            currency's smallest units. Not for Telegram Stars.
        suggested_tip_amounts (list[int]): Up to 4 tips to suggest, in
            increasing order, none above ``max_tip_amount``.
        provider_data (str): JSON data for the payment provider.
        photo_url (str): The URL of a photo of the product.
        photo_size (int): The photo's size, in bytes.
        photo_width (int): The photo's width, in pixels.
        photo_height (int): The photo's height, in pixels.
        need_name (bool): Ask for the user's full name.
        need_phone_number (bool): Ask for the user's phone number.
        need_email (bool): Ask for the user's email address.
        need_shipping_address (bool): Ask for a shipping address.
        send_phone_number_to_provider (bool): Pass the phone number on to the
            provider.
        send_email_to_provider (bool): Pass the email address on to the
            provider.
        is_flexible (bool): The final price depends on the shipping method.
    """

    def __init__(
        self,
        title: str,
        description: str,
        payload: str | bytes,
        currency: str,
        prices: list[LabeledPrice],
        *,
        provider_token: str | None = None,
        max_tip_amount: int | None = None,
        suggested_tip_amounts: list[int] | None = None,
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
    ) -> None:
        self.title = title
        self.description = description
        self.payload = payload
        self.currency = currency
        self.prices = prices
        self.provider_token = provider_token
        self.max_tip_amount = max_tip_amount
        self.suggested_tip_amounts = suggested_tip_amounts
        self.provider_data = provider_data
        self.photo_url = photo_url
        self.photo_size = photo_size
        self.photo_width = photo_width
        self.photo_height = photo_height
        self.need_name = need_name
        self.need_phone_number = need_phone_number
        self.need_email = need_email
        self.need_shipping_address = need_shipping_address
        self.send_phone_number_to_provider = send_phone_number_to_provider
        self.send_email_to_provider = send_email_to_provider
        self.is_flexible = is_flexible

    async def _write(
        self, client: Client, reply_markup: InlineKeyboardMarkup | None
    ) -> dict[str, Any]:
        from ..client.methods._invoice import _invoice

        invoice = _invoice(
            self.title,
            self.description,
            self.payload,
            self.currency,
            self.prices,
            provider_token=self.provider_token,
            max_tip_amount=self.max_tip_amount,
            suggested_tip_amounts=self.suggested_tip_amounts,
            provider_data=self.provider_data,
            photo_url=self.photo_url,
            photo_size=self.photo_size,
            photo_width=self.photo_width,
            photo_height=self.photo_height,
            need_name=self.need_name,
            need_phone_number=self.need_phone_number,
            need_email=self.need_email,
            need_shipping_address=self.need_shipping_address,
            send_phone_number_to_provider=self.send_phone_number_to_provider,
            send_email_to_provider=self.send_email_to_provider,
            is_flexible=self.is_flexible,
        )
        return {"kind": "invoice", **invoice, "reply_markup": await _markup(client, reply_markup)}


class InlineQueryResultsButton(Object):
    """A button shown above the results of an inline query, for
    :meth:`Client.answer_inline_query`.

    Give it exactly one of ``web_app`` and ``start_parameter``. New in
    oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str): The button's label.
        web_app (WebAppInfo): A Web App the button opens, which can send the
            user back to inline mode with ``switchInlineQuery``.
        start_parameter (str): The parameter of the ``/start`` message sent
            to the bot when the button opens a private chat with it: 1 to 64
            characters, ``A-Z``, ``a-z``, ``0-9``, ``_`` and ``-`` only.
    """

    def __init__(
        self,
        text: str,
        web_app: WebAppInfo | None = None,
        start_parameter: str | None = None,
    ) -> None:
        self.text = text
        self.web_app = web_app
        self.start_parameter = start_parameter


class InlineQueryResult(Object):
    """One result of an answer to an inline query.

    The base of the ``InlineQueryResult*`` classes: pass a list of those to
    :meth:`~oxigram.types.InlineQuery.answer` or
    :meth:`Client.answer_inline_query`.

    Attributes:
        type (str): The result's kind, such as ``"article"``, ``"photo"`` or
            ``"gif"``.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        input_message_content (InputMessageContent): A message to send instead
            of the result's own content, such as an
            :class:`InputTextMessageContent`.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
    """

    def __init__(
        self,
        type: str,
        id: str | None = None,
        input_message_content: InputMessageContent | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> None:
        self.type = type
        self.id = str(uuid.uuid4()) if id is None else str(id)
        self.input_message_content = input_message_content
        self.reply_markup = reply_markup

    async def _write(self, client: Client) -> dict[str, Any]:
        raise NotImplementedError

    async def _send_message(
        self, client: Client, default: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """The message picking the result sends: its input message content,
        else ``default`` (the result's own media without a caption when not
        given)."""
        if self.input_message_content is not None:
            return await self.input_message_content._write(client, self.reply_markup)
        message = default or {"kind": "auto", "message": "", "entities": None}
        return {**message, "reply_markup": await _markup(client, self.reply_markup)}

    def _descriptor(self, kind: str = "result", **fields: Any) -> dict[str, Any]:
        return {"kind": kind, "id": self.id, "type": self.type, **fields}

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id!r})"


class _CaptionedResult(InlineQueryResult):
    """A media result whose message carries a caption."""

    caption: str
    parse_mode: ParseMode | None
    caption_entities: list[MessageEntity] | None

    async def _caption_message(self, client: Client) -> dict[str, Any]:
        text, entities = await client._parse_text_entities(
            self.caption or "", self.parse_mode, self.caption_entities
        )
        return {
            "kind": "auto",
            "message": text,
            "entities": entities,
        }


class InlineQueryResultArticle(InlineQueryResult):
    """A result that sends a message, shown as a titled entry such as a link to an article.

    Picking it sends ``input_message_content``.

    Attributes:
        title (str): The title shown in the results list.
        input_message_content (InputMessageContent): The message to send when
            the result is picked.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        url (str): The URL of the article the result stands for.
        description (str): A short description shown under the title in the
            results list.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
        thumb_width (int): The thumbnail's width in pixels.
        thumb_height (int): The thumbnail's height in pixels.

    Example:
        ```python
        from oxigram.types import InlineQueryResultArticle, InputTextMessageContent

        result = InlineQueryResultArticle(
            title="Say hello",
            input_message_content=InputTextMessageContent("Hello, **world**!"),
            description="Sends a greeting",
        )
        await inline_query.answer([result])
        ```
    """

    def __init__(
        self,
        title: str,
        input_message_content: InputMessageContent,
        id: str | None = None,
        url: str | None = None,
        description: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        thumb_url: str | None = None,
        thumb_width: int = 0,
        thumb_height: int = 0,
    ) -> None:
        super().__init__("article", id, input_message_content, reply_markup)
        self.title = title
        self.url = url
        self.description = description
        self.thumb_url = thumb_url
        self.thumb_width = thumb_width
        self.thumb_height = thumb_height

    async def _write(self, client: Client) -> dict[str, Any]:
        thumb = (
            _web_document(
                self.thumb_url, "image/jpeg", _image_size(self.thumb_width, self.thumb_height)
            )
            if self.thumb_url
            else None
        )
        return self._descriptor(
            title=self.title,
            description=self.description,
            url=self.url,
            thumb=thumb,
            send_message=await self._send_message(client),
        )


class InlineQueryResultPhoto(_CaptionedResult):
    """A JPEG photo by URL, which Telegram downloads.

    Picking it sends the photo with its caption, or ``input_message_content``
    instead when given.

    Attributes:
        photo_url (str): The URL of the JPEG photo.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list;
            the photo itself when not given.
        photo_width (int): The photo's width in pixels.
        photo_height (int): The photo's height in pixels.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        title (str): The title shown in the results list.
        description (str): A short description shown under the title in the
            results list.
        caption (str): A caption to send with the photo.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the photo, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        photo_url: str,
        thumb_url: str | None = None,
        photo_width: int = 0,
        photo_height: int = 0,
        id: str | None = None,
        title: str | None = None,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("photo", id, input_message_content, reply_markup)
        self.photo_url = photo_url
        self.thumb_url = thumb_url
        self.photo_width = photo_width
        self.photo_height = photo_height
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    async def _write(self, client: Client) -> dict[str, Any]:
        photo = _web_document(
            self.photo_url, "image/jpeg", _image_size(self.photo_width, self.photo_height)
        )
        thumb = photo if self.thumb_url is None else _web_document(self.thumb_url, "image/jpeg")
        return self._descriptor(
            title=self.title,
            description=self.description,
            thumb=thumb,
            content=photo,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultAnimation(_CaptionedResult):
    """A GIF animation by URL, which Telegram downloads.

    Picking it sends the animation with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        animation_url (str): The URL of the GIF.
        animation_width (int): The animation's width in pixels.
        animation_height (int): The animation's height in pixels.
        animation_duration (int): The animation's length in seconds.
        thumb_url (str): The URL of a thumbnail shown in the results list; the
            animation itself when not given.
        thumb_mime_type (str): The thumbnail's MIME type.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        title (str): The title shown in the results list.
        description (str): A short description of the result. Not sent to
            Telegram at present.
        caption (str): A caption to send with the animation.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the animation, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        animation_url: str,
        animation_width: int = 0,
        animation_height: int = 0,
        animation_duration: int = 0,
        thumb_url: str | None = None,
        thumb_mime_type: str = "image/jpeg",
        id: str | None = None,
        title: str | None = None,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("gif", id, input_message_content, reply_markup)
        self.animation_url = animation_url
        self.animation_width = animation_width
        self.animation_height = animation_height
        self.animation_duration = animation_duration
        self.thumb_url = thumb_url
        self.thumb_mime_type = thumb_mime_type
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    async def _write(self, client: Client) -> dict[str, Any]:
        animation = _web_document(
            self.animation_url,
            "image/gif",
            {
                "kind": "video",
                "w": self.animation_width,
                "h": self.animation_height,
                "duration": self.animation_duration,
            },
        )
        thumb = (
            animation
            if self.thumb_url is None
            else _web_document(self.thumb_url, self.thumb_mime_type)
        )
        return self._descriptor(
            title=self.title,
            thumb=thumb,
            content=animation,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultVideo(_CaptionedResult):
    """A video by URL, or a web page that embeds a video.

    For a page with an embedded video player, set ``mime_type`` to
    ``"text/html"``. Picking it sends the video with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        video_url (str): The URL of the video file, or of the page embedding it.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
        title (str): The title shown in the results list.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        mime_type (str): The MIME type of ``video_url``: ``"video/mp4"`` for a
            video file, ``"text/html"`` for a page embedding one.
        video_width (int): The video's width in pixels.
        video_height (int): The video's height in pixels.
        video_duration (int): The video's length in seconds.
        description (str): A short description shown under the title in the
            results list.
        caption (str): A caption to send with the video.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the video, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        video_url: str,
        thumb_url: str,
        title: str,
        id: str | None = None,
        mime_type: str = "video/mp4",
        video_width: int = 0,
        video_height: int = 0,
        video_duration: int = 0,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("video", id, input_message_content, reply_markup)
        self.video_url = video_url
        self.thumb_url = thumb_url
        self.title = title
        self.mime_type = mime_type
        self.video_width = video_width
        self.video_height = video_height
        self.video_duration = video_duration
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    async def _write(self, client: Client) -> dict[str, Any]:
        video = _web_document(
            self.video_url,
            self.mime_type,
            {
                "kind": "video",
                "w": self.video_width,
                "h": self.video_height,
                "duration": self.video_duration,
            },
        )
        return self._descriptor(
            title=self.title,
            description=self.description,
            thumb=_web_document(self.thumb_url, "image/jpeg"),
            content=video,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultAudio(_CaptionedResult):
    """An MP3 audio file by URL, which Telegram downloads.

    Picking it sends the audio file with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        audio_url (str): The URL of the MP3 file.
        title (str): The track title, shown in the results list and the music
            player.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        performer (str): The performer shown in the music player.
        audio_duration (int): The audio's length in seconds.
        caption (str): A caption to send with the audio file.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the audio file, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        audio_url: str,
        title: str,
        id: str | None = None,
        performer: str = "",
        audio_duration: int = 0,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("audio", id, input_message_content, reply_markup)
        self.audio_url = audio_url
        self.title = title
        self.performer = performer
        self.audio_duration = audio_duration
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    async def _write(self, client: Client) -> dict[str, Any]:
        audio = _web_document(
            self.audio_url,
            "audio/mpeg",
            {
                "kind": "audio",
                "duration": self.audio_duration,
                "title": self.title,
                "performer": self.performer,
            },
        )
        return self._descriptor(
            title=self.title,
            content=audio,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultVoice(_CaptionedResult):
    """A voice note by URL, which Telegram downloads.

    The file should be OGG audio encoded with Opus. Picking it sends the voice
    note with its caption, or ``input_message_content`` instead when given.

    Attributes:
        voice_url (str): The URL of the voice note.
        title (str): The title shown in the results list.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        voice_duration (int): The voice note's length in seconds.
        caption (str): A caption to send with the voice note.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the voice note, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        voice_url: str,
        title: str,
        id: str | None = None,
        voice_duration: int = 0,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("voice", id, input_message_content, reply_markup)
        self.voice_url = voice_url
        self.title = title
        self.voice_duration = voice_duration
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    async def _write(self, client: Client) -> dict[str, Any]:
        voice = _web_document(
            self.voice_url,
            "audio/mpeg",
            {"kind": "audio", "duration": self.voice_duration, "title": self.title},
        )
        return self._descriptor(
            title=self.title,
            content=voice,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultDocument(_CaptionedResult):
    """A file by URL, which Telegram downloads and sends as a document.

    Telegram accepts PDF and ZIP files this way. Picking it sends the file with
    its caption, or ``input_message_content`` instead when given.

    Attributes:
        document_url (str): The URL of the file.
        title (str): The title shown in the results list.
        mime_type (str): The file's MIME type: ``"application/pdf"`` or
            ``"application/zip"``.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        caption (str): A caption to send with the file.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        description (str): A short description shown under the title in the
            results list.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the file, such as an :class:`InputTextMessageContent`.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
        thumb_width (int): The thumbnail's width in pixels.
        thumb_height (int): The thumbnail's height in pixels.
    """

    def __init__(
        self,
        document_url: str,
        title: str,
        mime_type: str = "application/zip",
        id: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        description: str = "",
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
        thumb_url: str | None = None,
        thumb_width: int = 0,
        thumb_height: int = 0,
    ) -> None:
        super().__init__("file", id, input_message_content, reply_markup)
        self.document_url = document_url
        self.title = title
        self.mime_type = mime_type
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.description = description
        self.thumb_url = thumb_url
        self.thumb_width = thumb_width
        self.thumb_height = thumb_height

    async def _write(self, client: Client) -> dict[str, Any]:
        thumb = (
            _web_document(
                self.thumb_url, "image/jpeg", _image_size(self.thumb_width, self.thumb_height)
            )
            if self.thumb_url
            else None
        )
        return self._descriptor(
            title=self.title,
            description=self.description,
            thumb=thumb,
            content=_web_document(self.document_url, self.mime_type),
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultLocation(InlineQueryResult):
    """A point on the map.

    Picking it sends the location, or ``input_message_content`` instead when
    given.

    Attributes:
        title (str): The title shown in the results list.
        latitude (float): The point's latitude in degrees.
        longitude (float): The point's longitude in degrees.
        horizontal_accuracy (float): How far off the point may be, in meters.
            Not sent to Telegram at present.
        live_period (int): For a live location, how many seconds it keeps
            updating.
        heading (int): For a live location, the direction the user is moving, in
            degrees.
        proximity_alert_radius (int): For a live location, the distance in
            meters at which the chat is alerted that another member came close.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the location, such as an :class:`InputTextMessageContent`.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
            Not sent to Telegram at present.
        thumb_width (int): The thumbnail's width in pixels. Not sent to Telegram
            at present.
        thumb_height (int): The thumbnail's height in pixels. Not sent to
            Telegram at present.
    """

    def __init__(
        self,
        title: str,
        latitude: float,
        longitude: float,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
        id: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
        thumb_url: str | None = None,
        thumb_width: int = 0,
        thumb_height: int = 0,
    ) -> None:
        super().__init__("location", id, input_message_content, reply_markup)
        self.title = title
        self.latitude = latitude
        self.longitude = longitude
        self.horizontal_accuracy = horizontal_accuracy
        self.live_period = live_period
        self.heading = heading
        self.proximity_alert_radius = proximity_alert_radius
        self.thumb_url = thumb_url
        self.thumb_width = thumb_width
        self.thumb_height = thumb_height

    async def _write(self, client: Client) -> dict[str, Any]:
        geo = {
            "kind": "geo",
            "latitude": self.latitude,
            "longitude": self.longitude,
            "heading": self.heading,
            "period": self.live_period,
            "proximity_notification_radius": self.proximity_alert_radius,
        }
        return self._descriptor(
            title=self.title, send_message=await self._send_message(client, geo)
        )


class InlineQueryResultVenue(InlineQueryResult):
    """A venue: a named place on the map, optionally a Foursquare or Google Places one.

    Picking it sends the venue, or ``input_message_content`` instead when given.
    Give either the Foursquare fields or the Google ones: when both are given,
    the Foursquare ones are sent.

    Attributes:
        title (str): The venue's name, also shown in the results list.
        address (str): The venue's address.
        latitude (float): The venue's latitude in degrees.
        longitude (float): The venue's longitude in degrees.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        foursquare_id (str): The venue's Foursquare id.
        foursquare_type (str): The venue's Foursquare type.
        google_place_id (str): The venue's Google Places id.
        google_place_type (str): The venue's Google Places type.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the venue, such as an :class:`InputTextMessageContent`.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
            Not sent to Telegram at present.
        thumb_width (int): The thumbnail's width in pixels. Not sent to Telegram
            at present.
        thumb_height (int): The thumbnail's height in pixels. Not sent to
            Telegram at present.
    """

    def __init__(
        self,
        title: str,
        address: str,
        latitude: float,
        longitude: float,
        id: str | None = None,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        google_place_id: str | None = None,
        google_place_type: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
        thumb_url: str | None = None,
        thumb_width: int = 0,
        thumb_height: int = 0,
    ) -> None:
        super().__init__("venue", id, input_message_content, reply_markup)
        self.title = title
        self.address = address
        self.latitude = latitude
        self.longitude = longitude
        self.foursquare_id = foursquare_id
        self.foursquare_type = foursquare_type
        self.google_place_id = google_place_id
        self.google_place_type = google_place_type
        self.thumb_url = thumb_url
        self.thumb_width = thumb_width
        self.thumb_height = thumb_height

    async def _write(self, client: Client) -> dict[str, Any]:
        venue = _venue(
            self.latitude,
            self.longitude,
            self.title,
            self.address,
            self.foursquare_id,
            self.foursquare_type,
            self.google_place_id,
            self.google_place_type,
        )
        return self._descriptor(
            title=self.title, send_message=await self._send_message(client, venue)
        )


class InlineQueryResultContact(InlineQueryResult):
    """A contact card with a phone number.

    Picking it sends the contact, or ``input_message_content`` instead when
    given. The contact's first name is the result's title in the list.

    Attributes:
        phone_number (str): The contact's phone number.
        first_name (str): The contact's first name.
        last_name (str): The contact's last name.
        vcard (str): More data about the contact, as a vCard.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the contact, such as an :class:`InputTextMessageContent`.
        thumb_url (str): The URL of a JPEG thumbnail shown in the results list.
        thumb_width (int): The thumbnail's width in pixels.
        thumb_height (int): The thumbnail's height in pixels.
    """

    def __init__(
        self,
        phone_number: str,
        first_name: str,
        last_name: str = "",
        vcard: str = "",
        id: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
        thumb_url: str | None = None,
        thumb_width: int = 0,
        thumb_height: int = 0,
    ) -> None:
        super().__init__("contact", id, input_message_content, reply_markup)
        self.phone_number = phone_number
        self.first_name = first_name
        self.last_name = last_name
        self.vcard = vcard
        self.thumb_url = thumb_url
        self.thumb_width = thumb_width
        self.thumb_height = thumb_height

    async def _write(self, client: Client) -> dict[str, Any]:
        contact = {
            "kind": "contact",
            "phone_number": self.phone_number,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "vcard": self.vcard,
        }
        thumb = (
            _web_document(
                self.thumb_url, "image/jpg", _image_size(self.thumb_width, self.thumb_height)
            )
            if self.thumb_url
            else None
        )
        return self._descriptor(
            title=self.first_name,
            thumb=thumb,
            send_message=await self._send_message(client, contact),
        )


class InlineQueryResultGame(InlineQueryResult):
    """A game: picking it sends the game.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        game_short_name (str): The game's short name, its unique identifier,
            as set up with BotFather.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message. When given, its first button must start the game:
            a :class:`~oxigram.types.CallbackGame` one.
    """

    def __init__(
        self,
        game_short_name: str,
        id: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
    ) -> None:
        super().__init__("game", id, None, reply_markup)
        self.game_short_name = game_short_name

    async def _write(self, client: Client) -> dict[str, Any]:
        return self._descriptor(
            "game",
            short_name=self.game_short_name,
            send_message=await self._send_message(client, {"kind": "game"}),
        )


class _CachedResult(_CaptionedResult):
    """Media already on Telegram's servers, by file_id."""

    _file_id: str
    _kind: str = "document"
    title: str | None = None
    description: str | None = None

    async def _write(self, client: Client) -> dict[str, Any]:
        return self._descriptor(
            self._kind,
            title=self.title,
            description=self.description,
            file_id=self._file_id,
            send_message=await self._send_message(client, await self._caption_message(client)),
        )


class InlineQueryResultCachedPhoto(_CachedResult):
    """A photo already on Telegram, by its ``file_id``.

    Picking it sends the photo with its caption, or ``input_message_content``
    instead when given.

    Attributes:
        photo_file_id (str): The ``file_id`` of the photo.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        title (str): The title shown in the results list.
        description (str): A short description shown under the title in the
            results list.
        caption (str): A caption to send with the photo.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the photo, such as an :class:`InputTextMessageContent`.
    """

    _kind = "photo"

    def __init__(
        self,
        photo_file_id: str,
        id: str | None = None,
        title: str | None = None,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("photo", id, input_message_content, reply_markup)
        self.photo_file_id = self._file_id = photo_file_id
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedAnimation(_CachedResult):
    """A animation already on Telegram, by its ``file_id``.

    Picking it sends the animation with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        animation_file_id (str): The ``file_id`` of the animation.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        title (str): The title shown in the results list.
        caption (str): A caption to send with the animation.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the animation, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        animation_file_id: str,
        id: str | None = None,
        title: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("gif", id, input_message_content, reply_markup)
        self.animation_file_id = self._file_id = animation_file_id
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedAudio(_CachedResult):
    """A audio file already on Telegram, by its ``file_id``.

    Picking it sends the audio file with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        audio_file_id (str): The ``file_id`` of the audio file.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        caption (str): A caption to send with the audio file.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the audio file, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        audio_file_id: str,
        id: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("audio", id, input_message_content, reply_markup)
        self.audio_file_id = self._file_id = audio_file_id
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedDocument(_CachedResult):
    """A file already on Telegram, by its ``file_id``.

    Picking it sends the file with its caption, or ``input_message_content``
    instead when given.

    Attributes:
        document_file_id (str): The ``file_id`` of the file.
        title (str): The title shown in the results list.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        description (str): A short description shown under the title in the
            results list.
        caption (str): A caption to send with the file.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the file, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        document_file_id: str,
        title: str,
        id: str | None = None,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("file", id, input_message_content, reply_markup)
        self.document_file_id = self._file_id = document_file_id
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedVideo(_CachedResult):
    """A video already on Telegram, by its ``file_id``.

    Picking it sends the video with its caption, or ``input_message_content``
    instead when given.

    Attributes:
        video_file_id (str): The ``file_id`` of the video.
        title (str): The title shown in the results list.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        description (str): A short description shown under the title in the
            results list.
        caption (str): A caption to send with the video.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the video, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        video_file_id: str,
        title: str,
        id: str | None = None,
        description: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("video", id, input_message_content, reply_markup)
        self.video_file_id = self._file_id = video_file_id
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedVoice(_CachedResult):
    """A voice note already on Telegram, by its ``file_id``.

    Picking it sends the voice note with its caption, or
    ``input_message_content`` instead when given.

    Attributes:
        voice_file_id (str): The ``file_id`` of the voice note.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        title (str): The title shown in the results list.
        caption (str): A caption to send with the voice note.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send with
            ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the voice note, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        voice_file_id: str,
        id: str | None = None,
        title: str | None = None,
        caption: str = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("voice", id, input_message_content, reply_markup)
        self.voice_file_id = self._file_id = voice_file_id
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities


class InlineQueryResultCachedSticker(_CachedResult):
    """A sticker already on Telegram, by its ``file_id``.

    Picking it sends the sticker, without a caption, or
    ``input_message_content`` instead when given.

    Attributes:
        sticker_file_id (str): The ``file_id`` of the sticker.
        id (str): The result's id, unique among the results of one answer; a
            random UUID when not given. A
            :class:`~oxigram.types.ChosenInlineResult` reports the picked
            result's id as ``result_id``.
        reply_markup (InlineKeyboardMarkup): An inline keyboard to attach to the
            sent message.
        input_message_content (InputMessageContent): A message to send instead
            of the sticker, such as an :class:`InputTextMessageContent`.
    """

    def __init__(
        self,
        sticker_file_id: str,
        id: str | None = None,
        reply_markup: InlineKeyboardMarkup | None = None,
        input_message_content: InputMessageContent | None = None,
    ) -> None:
        super().__init__("sticker", id, input_message_content, reply_markup)
        self.sticker_file_id = self._file_id = sticker_file_id
        self.caption = ""
        self.parse_mode = None
        self.caption_entities = None
