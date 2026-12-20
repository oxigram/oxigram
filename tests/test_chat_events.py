"""Chat events, past Pyrogram 2.0.106: chat backgrounds, write access,
proximity alerts, auto-delete timers, chat owners, paid-message prices, and
what the shims see."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageServiceType
from oxigram.types import (
    BackgroundFillFreeformGradient,
    BackgroundFillSolid,
    BackgroundTypeChatTheme,
    BackgroundTypeFill,
    BackgroundTypePattern,
    BackgroundTypeWallpaper,
    Document,
    Message,
)

DOCUMENT = {
    "v": 1,
    "file_id": "AQAD",
    "file_unique_id": "AgAD",
    "mime_type": "image/jpeg",
    "file_size": 1000,
    "date": 1750000000,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_chat_events", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def background(kind):
    app, msg = message(service="chat_background_set", chat_background_set={"v": 1, "type": kind})
    assert msg.service is MessageServiceType.CHAT_BACKGROUND_SET
    assert asyncio.run(filters.chat_background_set(app, msg))
    return msg.chat_background_set.type


def test_chat_backgrounds():
    fill = background(
        {"type": "fill", "fill": {"type": "solid", "color": 255}, "dark_theme_dimming": 30}
    )
    assert isinstance(fill, BackgroundTypeFill)
    assert isinstance(fill.fill, BackgroundFillSolid)
    assert (fill.fill.color, fill.dark_theme_dimming) == (255, 30)

    wallpaper = background(
        {"type": "wallpaper", "document": DOCUMENT, "dark_theme_dimming": 0, "is_blurred": True}
    )
    assert isinstance(wallpaper, BackgroundTypeWallpaper)
    assert isinstance(wallpaper.document, Document)
    assert wallpaper.document.mime_type == "image/jpeg"
    assert (wallpaper.is_blurred, wallpaper.is_moving) == (True, False)

    pattern = background(
        {
            "type": "pattern",
            "document": DOCUMENT,
            "fill": {"type": "freeform_gradient", "colors": [1, 2, 3, 4]},
            "intensity": 60,
            "is_inverted": True,
            "is_moving": False,
        }
    )
    assert isinstance(pattern, BackgroundTypePattern)
    assert isinstance(pattern.fill, BackgroundFillFreeformGradient)
    assert pattern.fill.colors == [1, 2, 3, 4]
    assert (pattern.intensity, pattern.is_inverted) == (60, True)

    theme = background({"type": "chat_theme", "theme_name": "🌸"})
    assert isinstance(theme, BackgroundTypeChatTheme)
    assert theme.theme_name == "🌸"


def test_write_access_and_proximity_alerts():
    app, msg = message(
        service="write_access_allowed",
        write_access_allowed={"web_app_name": "shop", "from_request": None},
    )
    assert msg.service is MessageServiceType.WRITE_ACCESS_ALLOWED
    allowed = msg.write_access_allowed
    assert (allowed.web_app_name, allowed.from_request, allowed.from_attachment_menu) == (
        "shop",
        None,
        None,
    )
    assert asyncio.run(filters.write_access_allowed(app, msg))

    app, msg = message(
        service="proximity_alert_triggered",
        proximity_alert_triggered={
            "traveler": {"v": 1, "id": 3},
            "watcher": {"v": 1, "id": 4},
            "distance": 50,
        },
    )
    assert msg.service is MessageServiceType.PROXIMITY_ALERT_TRIGGERED
    alert = msg.proximity_alert_triggered
    assert (alert.traveler.id, alert.watcher.id, alert.distance) == (3, 4, 50)
    assert asyncio.run(filters.proximity_alert_triggered(app, msg))


def test_auto_delete_timer_and_owners():
    app, msg = message(
        service="message_auto_delete_timer_changed",
        message_auto_delete_timer_changed={"message_auto_delete_time": 86400},
    )
    assert msg.service is MessageServiceType.MESSAGE_AUTO_DELETE_TIMER_CHANGED
    assert msg.message_auto_delete_timer_changed.message_auto_delete_time == 86400
    assert asyncio.run(filters.message_auto_delete_timer_changed(app, msg))

    app, msg = message(service="chat_owner_left", chat_owner_left={"new_owner": None})
    assert msg.service is MessageServiceType.CHAT_OWNER_LEFT
    assert msg.chat_owner_left.new_owner is None
    assert asyncio.run(filters.chat_owner_left(app, msg))

    app, msg = message(
        service="chat_owner_changed", chat_owner_changed={"new_owner": {"v": 1, "id": 9}}
    )
    assert msg.service is MessageServiceType.CHAT_OWNER_CHANGED
    assert msg.chat_owner_changed.new_owner.id == 9
    assert asyncio.run(filters.chat_owner_changed(app, msg))


def test_paid_message_prices():
    app, msg = message(
        service="paid_message_price_changed",
        paid_message_price_changed={"paid_message_star_count": 25},
    )
    assert msg.service is MessageServiceType.PAID_MESSAGE_PRICE_CHANGED
    assert msg.paid_message_price_changed.paid_message_star_count == 25
    assert asyncio.run(filters.paid_message_price_changed(app, msg))

    app, msg = message(
        service="direct_message_price_changed",
        direct_message_price_changed={
            "are_direct_messages_enabled": True,
            "direct_message_star_count": 10,
        },
    )
    assert msg.service is MessageServiceType.DIRECT_MESSAGE_PRICE_CHANGED
    changed = msg.direct_message_price_changed
    assert (changed.are_direct_messages_enabled, changed.direct_message_star_count) == (True, 10)
    assert asyncio.run(filters.direct_message_price_changed(app, msg))

    app, msg = message(service="paid_messages_waived", paid_messages_waived={})
    assert msg.service is MessageServiceType.PAID_MESSAGES_WAIVED
    assert msg.paid_messages_waived is not None
    assert asyncio.run(filters.paid_messages_waived(app, msg))


def test_the_shims_see_no_new_kinds():
    _, msg = message(
        pyrogram.Client,
        service="chat_owner_changed",
        chat_owner_changed={"new_owner": {"v": 1, "id": 9}},
    )
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        service="message_auto_delete_timer_changed",
        message_auto_delete_timer_changed={"message_auto_delete_time": 60},
    )
    assert msg.service is None
