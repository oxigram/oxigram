//! Chat events (past Pyrogram 2.0.106): the chat background, write-access,
//! proximity-alert, auto-delete-timer, chat-owner, paid-message-price and
//! paid-messages-waived service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::file_id::FILE_TYPE_DOCUMENT;

use super::*;

/// A wallpaper's colors as schema `background_fill` (the Bot API's
/// `BackgroundFill`): one color is solid, two a gradient, three or four a
/// freeform gradient. `null` without any color.
fn fill_json(settings: &tl::types::WallPaperSettings) -> Value {
    let colors: Vec<i32> = [
        settings.background_color,
        settings.second_background_color,
        settings.third_background_color,
        settings.fourth_background_color,
    ]
    .into_iter()
    .flatten()
    .collect();
    match colors.as_slice() {
        [] => Value::Null,
        [color] => json!({"type": "solid", "color": color}),
        [top, bottom] => json!({
            "type": "gradient",
            "top_color": top,
            "bottom_color": bottom,
            "rotation_angle": settings.rotation.unwrap_or(0),
        }),
        colors => json!({"type": "freeform_gradient", "colors": colors}),
    }
}

/// A wallpaper's file as schema `document`.
fn wallpaper_document_json(document: &tl::enums::Document) -> Value {
    let tl::enums::Document::Document(doc) = document else {
        return Value::Null;
    };
    let parts = document_parts(doc);
    let mut map = document_common_json(&parts, FILE_TYPE_DOCUMENT);
    map.insert("thumbs".into(), document_thumbs_json(&parts));
    Value::Object(map)
}

/// A `WallPaper` as schema `chat_background` (the Bot API's
/// `ChatBackground`), its `type` one of the Bot API's `BackgroundType`s:
/// a pattern or a wallpaper for one with a file, a chat theme for one
/// with an emoticon, else a fill.
pub(crate) fn chat_background_json(wallpaper: &tl::enums::WallPaper) -> Value {
    let default_settings = tl::types::WallPaperSettings {
        blur: false,
        motion: false,
        background_color: None,
        second_background_color: None,
        third_background_color: None,
        fourth_background_color: None,
        intensity: None,
        rotation: None,
        emoticon: None,
    };
    let settings = |s: &Option<tl::enums::WallPaperSettings>| match s {
        Some(tl::enums::WallPaperSettings::Settings(s)) => s.clone(),
        None => default_settings.clone(),
    };
    let background = match wallpaper {
        tl::enums::WallPaper::Paper(w) => {
            let s = settings(&w.settings);
            let intensity = s.intensity.unwrap_or(0);
            if w.pattern {
                // a negative intensity inverts the pattern (dark themes)
                json!({
                    "type": "pattern",
                    "document": wallpaper_document_json(&w.document),
                    "fill": fill_json(&s),
                    "intensity": intensity.abs(),
                    "is_inverted": intensity < 0,
                    "is_moving": s.motion,
                })
            } else {
                json!({
                    "type": "wallpaper",
                    "document": wallpaper_document_json(&w.document),
                    "dark_theme_dimming": intensity,
                    "is_blurred": s.blur,
                    "is_moving": s.motion,
                })
            }
        }
        tl::enums::WallPaper::NoFile(w) => {
            let s = settings(&w.settings);
            match &s.emoticon {
                Some(emoticon) => json!({"type": "chat_theme", "theme_name": emoticon}),
                None => json!({
                    "type": "fill",
                    "fill": fill_json(&s),
                    "dark_theme_dimming": s.intensity.unwrap_or(0),
                }),
            }
        }
    };
    versioned(json!({"type": background}))
}

/// The user a peer is, as schema `user` (`null` for a chat).
fn peer_user(peer: &tl::enums::Peer, users: &[tl::enums::User]) -> Value {
    match peer {
        tl::enums::Peer::User(p) => user_or_stub(users, p.user_id),
        _ => Value::Null,
    }
}

/// Whether a message's chat is a channel (not a supergroup).
pub(crate) fn is_broadcast(peer: &tl::enums::Peer, chats: &[tl::enums::Chat]) -> bool {
    match peer {
        tl::enums::Peer::Channel(p) => matches!(
            find_chat(chats, p.channel_id),
            Some(tl::enums::Chat::Channel(c)) if c.broadcast
        ),
        _ => false,
    }
}

/// The `(service kind, value)` of a chat-event action.
pub(crate) fn action_fields(
    m: &tl::types::MessageService,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match &m.action {
        A::SetChatWallPaper(a) => ("chat_background_set", chat_background_json(&a.wallpaper)),
        A::BotAllowed(a) => (
            "write_access_allowed",
            json!({
                "from_request": a.from_request.then_some(true),
                "web_app_name": match &a.app {
                    Some(tl::enums::BotApp::App(app)) => Some(&app.short_name),
                    _ => None,
                },
                "from_attachment_menu": a.attach_menu.then_some(true),
            }),
        ),
        // the bot's owner invited the user to the private chat with the bot
        A::BotInvite(a) => (
            "write_access_allowed",
            json!({"inviter": user_or_stub(users, a.inviter_id)}),
        ),
        A::GeoProximityReached(a) => (
            "proximity_alert_triggered",
            json!({
                "traveler": peer_user(&a.from_id, users),
                "watcher": peer_user(&a.to_id, users),
                "distance": a.distance,
            }),
        ),
        A::SetMessagesTtl(a) => (
            "message_auto_delete_timer_changed",
            json!({"message_auto_delete_time": a.period}),
        ),
        // the owner left; the user named takes over unless they return
        A::NewCreatorPending(a) => (
            "chat_owner_left",
            json!({
                "new_owner": (a.new_creator_id != 0).then(|| user_or_stub(users, a.new_creator_id)),
            }),
        ),
        A::ChangeCreator(a) => (
            "chat_owner_changed",
            json!({"new_owner": user_or_stub(users, a.new_creator_id)}),
        ),
        // in a channel the price is that of its direct messages
        A::PaidMessagesPrice(a) if is_broadcast(&m.peer_id, chats) => (
            "direct_message_price_changed",
            json!({
                "are_direct_messages_enabled": a.broadcast_messages_allowed,
                "direct_message_star_count": if a.broadcast_messages_allowed { a.stars } else { 0 },
            }),
        ),
        A::PaidMessagesPrice(a) => (
            "paid_message_price_changed",
            json!({"paid_message_star_count": a.stars}),
        ),
        A::NoPaidMessagesTokenUsed => ("paid_messages_waived", json!({})),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn service(
        action: tl::enums::MessageAction,
        peer: tl::enums::Peer,
    ) -> tl::types::MessageService {
        tl::types::MessageService {
            out: false,
            mentioned: false,
            media_unread: false,
            reactions_are_possible: false,
            silent: false,
            post: false,
            legacy: false,
            id: 1,
            from_id: None,
            peer_id: peer,
            saved_peer_id: None,
            reply_to: None,
            date: 0,
            action,
            reactions: None,
            ttl_period: None,
        }
    }

    fn fields(action: tl::enums::MessageAction) -> (&'static str, Value) {
        let peer = tl::enums::Peer::User(tl::types::PeerUser { user_id: 1 });
        action_fields(&service(action, peer), &[], &[]).unwrap()
    }

    fn settings(colors: &[i32], intensity: Option<i32>) -> tl::types::WallPaperSettings {
        tl::types::WallPaperSettings {
            blur: true,
            motion: false,
            background_color: colors.first().copied(),
            second_background_color: colors.get(1).copied(),
            third_background_color: colors.get(2).copied(),
            fourth_background_color: colors.get(3).copied(),
            intensity,
            rotation: colors.get(1).map(|_| 45),
            emoticon: None,
        }
    }

    fn document() -> tl::enums::Document {
        tl::enums::Document::Document(tl::types::Document {
            id: 5,
            access_hash: 6,
            file_reference: vec![],
            date: 100,
            mime_type: "image/jpeg".into(),
            size: 1000,
            thumbs: None,
            video_thumbs: None,
            dc_id: 2,
            attributes: vec![],
        })
    }

    #[test]
    fn backgrounds() {
        let no_file = |s: tl::types::WallPaperSettings| {
            chat_background_json(&tl::enums::WallPaper::NoFile(tl::types::WallPaperNoFile {
                id: 1,
                default: false,
                dark: false,
                settings: Some(tl::enums::WallPaperSettings::Settings(s)),
            }))
        };
        let value = no_file(settings(&[0xff0000], Some(30)));
        assert_eq!(value["type"]["type"], "fill");
        assert_eq!(
            value["type"]["fill"],
            json!({"type": "solid", "color": 0xff0000})
        );
        assert_eq!(value["type"]["dark_theme_dimming"], 30);
        let value = no_file(settings(&[1, 2], None));
        assert_eq!(value["type"]["fill"]["type"], "gradient");
        assert_eq!(value["type"]["fill"]["rotation_angle"], 45);
        let value = no_file(settings(&[1, 2, 3], None));
        assert_eq!(value["type"]["fill"]["colors"], json!([1, 2, 3]));
        let mut themed = settings(&[], None);
        themed.emoticon = Some("🌸".into());
        let value = no_file(themed);
        assert_eq!(
            value["type"],
            json!({"type": "chat_theme", "theme_name": "🌸"})
        );

        let paper = |pattern: bool, s: tl::types::WallPaperSettings| {
            chat_background_json(&tl::enums::WallPaper::Paper(tl::types::WallPaper {
                id: 1,
                creator: false,
                default: false,
                pattern,
                dark: false,
                access_hash: 2,
                slug: "slug".into(),
                document: document(),
                settings: Some(tl::enums::WallPaperSettings::Settings(s)),
            }))
        };
        let value = paper(false, settings(&[], Some(20)));
        assert_eq!(value["type"]["type"], "wallpaper");
        assert_eq!(value["type"]["document"]["mime_type"], "image/jpeg");
        assert_eq!(value["type"]["is_blurred"], true);
        assert_eq!(value["type"]["dark_theme_dimming"], 20);
        let value = paper(true, settings(&[7], Some(-60)));
        assert_eq!(value["type"]["type"], "pattern");
        assert_eq!(value["type"]["intensity"], 60);
        assert_eq!(value["type"]["is_inverted"], true);
        assert_eq!(value["type"]["fill"]["color"], 7);
    }

    #[test]
    fn chat_event_services() {
        use tl::enums::MessageAction as A;
        let (kind, value) = fields(A::BotAllowed(tl::types::MessageActionBotAllowed {
            attach_menu: true,
            from_request: false,
            domain: None,
            app: None,
        }));
        assert_eq!(kind, "write_access_allowed");
        assert_eq!(value["from_attachment_menu"], true);
        assert_eq!(value["from_request"], Value::Null);
        let (kind, value) = fields(A::BotInvite(tl::types::MessageActionBotInvite {
            inviter_id: 3,
        }));
        assert_eq!(kind, "write_access_allowed");
        assert_eq!(value["inviter"]["id"], 3);
        assert_eq!(value["from_attachment_menu"], Value::Null);

        let (kind, value) = fields(A::GeoProximityReached(
            tl::types::MessageActionGeoProximityReached {
                from_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 3 }),
                to_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 4 }),
                distance: 50,
            },
        ));
        assert_eq!(kind, "proximity_alert_triggered");
        assert_eq!(value["traveler"]["id"], 3);
        assert_eq!(value["watcher"]["id"], 4);
        assert_eq!(value["distance"], 50);

        let (kind, value) = fields(A::SetMessagesTtl(tl::types::MessageActionSetMessagesTtl {
            period: 86400,
            auto_setting_from: None,
        }));
        assert_eq!(kind, "message_auto_delete_timer_changed");
        assert_eq!(value["message_auto_delete_time"], 86400);

        let (kind, value) = fields(A::NewCreatorPending(
            tl::types::MessageActionNewCreatorPending { new_creator_id: 0 },
        ));
        assert_eq!(kind, "chat_owner_left");
        assert_eq!(value["new_owner"], Value::Null);
        let (kind, value) = fields(A::ChangeCreator(tl::types::MessageActionChangeCreator {
            new_creator_id: 9,
        }));
        assert_eq!(kind, "chat_owner_changed");
        assert_eq!(value["new_owner"]["id"], 9);

        let (kind, _) = fields(A::NoPaidMessagesTokenUsed);
        assert_eq!(kind, "paid_messages_waived");
    }

    #[test]
    fn paid_message_prices() {
        let action = || {
            tl::enums::MessageAction::PaidMessagesPrice(tl::types::MessageActionPaidMessagesPrice {
                broadcast_messages_allowed: true,
                stars: 25,
            })
        };
        let peer = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 9 });
        let (kind, value) = action_fields(&service(action(), peer.clone()), &[], &[]).unwrap();
        // without the chat, a channel id is taken for a supergroup
        assert_eq!(kind, "paid_message_price_changed");
        assert_eq!(value["paid_message_star_count"], 25);
        let channel = crate::convert::tests::tl_channel(9, "News", false);
        let (kind, value) = action_fields(&service(action(), peer), &[], &[channel]).unwrap();
        assert_eq!(kind, "direct_message_price_changed");
        assert_eq!(value["are_direct_messages_enabled"], true);
        assert_eq!(value["direct_message_star_count"], 25);
    }
}
