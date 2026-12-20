//! The Bot API's `ChatFullInfo` fields past Pyrogram 2.0.106, as `get_chat`
//! adds them to its chat: business details, birthdates, ratings, gift
//! settings, boosts and the chats a chat leads to.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::bot_services::community_json;
use super::share_themes::{share_theme_json, ton_wallet_card_json};
use super::widgets;
use super::*;

/// The keys every full chat carries (`null` when unset), so the shape is
/// the same for every kind of chat.
const FULL_INFO_KEYS: [&str; 20] = [
    "max_reaction_count",
    "unrestrict_boost_count",
    "custom_emoji_sticker_set_name",
    "has_visible_history",
    "business_intro",
    "business_location",
    "business_opening_hours",
    "birthdate",
    "personal_chat",
    "can_send_paid_media",
    "accepted_gift_types",
    "paid_message_star_count",
    "rating",
    "first_profile_audio",
    "parent_chat",
    "guard_bot",
    "profile_widget",
    "community",
    "ton_wallet_card",
    "share_theme",
];

/// Every full-info key, set from `fields` or `null`.
fn full_info(fields: Vec<(&'static str, Value)>) -> Vec<(&'static str, Value)> {
    let mut out: Vec<(&'static str, Value)> = FULL_INFO_KEYS
        .iter()
        .map(|key| (*key, Value::Null))
        .collect();
    for (key, value) in fields {
        debug_assert!(
            FULL_INFO_KEYS.contains(&key),
            "{key} is not a full-info key"
        );
        if let Some(slot) = out.iter_mut().find(|(k, _)| *k == key) {
            slot.1 = value;
        }
    }
    out
}

/// A birthday as schema `birthdate`.
pub(super) fn birthdate_json(birthday: &tl::enums::Birthday) -> Value {
    let tl::enums::Birthday::Birthday(birthday) = birthday;
    json!({"day": birthday.day, "month": birthday.month, "year": birthday.year})
}

/// A business intro as schema `business_intro`; empty texts are `null`.
fn business_intro_json(intro: &tl::enums::BusinessIntro) -> Value {
    let tl::enums::BusinessIntro::Intro(intro) = intro;
    json!({
        "title": (!intro.title.is_empty()).then_some(&intro.title),
        "message": (!intro.description.is_empty()).then_some(&intro.description),
        "sticker": intro.sticker.as_ref().and_then(custom_emoji_sticker_json),
    })
}

/// A business location as schema `business_location`.
fn business_location_json(location: &tl::enums::BusinessLocation) -> Value {
    let tl::enums::BusinessLocation::Location(location) = location;
    json!({
        "address": location.address,
        "location": location.geo_point.as_ref().map_or(Value::Null, location_media_json),
    })
}

/// Business work hours as schema `business_opening_hours`: minutes of the
/// week, from Monday 00:00.
fn business_opening_hours_json(hours: &tl::enums::BusinessWorkHours) -> Value {
    let tl::enums::BusinessWorkHours::Hours(hours) = hours;
    let intervals: Vec<Value> = hours
        .weekly_open
        .iter()
        .map(|tl::enums::BusinessWeeklyOpen::Open(open)| {
            json!({"opening_minute": open.start_minute, "closing_minute": open.end_minute})
        })
        .collect();
    json!({"time_zone_name": hours.timezone_id, "opening_hours": intervals})
}

/// The gifts a user accepts as schema `accepted_gift_types`: every kind
/// unless the settings disallow it.
pub(super) fn accepted_gift_types_json(
    settings: Option<&tl::enums::DisallowedGiftsSettings>,
) -> Value {
    let disallowed = settings.map(|tl::enums::DisallowedGiftsSettings::Settings(s)| s);
    let accepts =
        |off: fn(&tl::types::DisallowedGiftsSettings) -> bool| !disallowed.is_some_and(off);
    json!({
        "unlimited_gifts": accepts(|s| s.disallow_unlimited_stargifts),
        "limited_gifts": accepts(|s| s.disallow_limited_stargifts),
        "unique_gifts": accepts(|s| s.disallow_unique_stargifts),
        "premium_subscription": accepts(|s| s.disallow_premium_gifts),
        "gifts_from_channels": accepts(|s| s.disallow_stargifts_from_channels),
    })
}

/// A Stars rating as schema `rating` (the Bot API's `UserRating`).
fn rating_json(rating: &tl::enums::StarsRating) -> Value {
    let tl::enums::StarsRating::Rating(rating) = rating;
    json!({
        "level": rating.level,
        "rating": rating.stars,
        "current_level_rating": rating.current_level_stars,
        "next_level_rating": rating.next_level_stars,
    })
}

/// A profile's audio as schema `audio`; `null` unless the document is one.
fn profile_audio_json(document: &tl::enums::Document) -> Value {
    let tl::enums::Document::Document(doc) = document else {
        return Value::Null;
    };
    match document_parts(doc).audio {
        Some(audio) if !audio.voice => document_json(document).unwrap_or(Value::Null),
        _ => Value::Null,
    }
}

/// A user's profile audios (`users.savedMusic`) as schema
/// `{"total_count", "audios"}`, the Bot API's `UserProfileAudios`; a
/// not-modified reply carries the count alone.
pub(crate) fn profile_audios_json(reply: &tl::enums::users::SavedMusic) -> Value {
    let (count, documents) = match reply {
        tl::enums::users::SavedMusic::Music(music) => (music.count, music.documents.as_slice()),
        tl::enums::users::SavedMusic::NotModified(music) => (music.count, &[][..]),
    };
    let audios: Vec<Value> = documents
        .iter()
        .map(profile_audio_json)
        .filter(|audio| !audio.is_null())
        .collect();
    json!({"total_count": count, "audios": audios})
}

/// A bot's profile widget as schema `profile_widget` (TDLib's
/// `botProfileWidget`; the Bot API has none): its HTML, its public data
/// and the data it shows the account.
fn profile_widget_json(widget: &tl::enums::BotProfileWidget) -> Value {
    let tl::enums::BotProfileWidget::Widget(w) = widget;
    json!({
        "html": widgets::widget_html(&w.payload),
        "public_data": w.public_data.as_deref().unwrap_or_default(),
        "chat_data": w.chat_data.as_deref().unwrap_or_default(),
        "can_send_queries": w.can_query,
        "can_send_background_queries": w.background_query,
    })
}

/// A set's short name.
fn set_name(set: &tl::enums::StickerSet) -> Value {
    let tl::enums::StickerSet::Set(set) = set;
    json!(set.short_name)
}

/// The community a chat or bot belongs to, as schema `community`.
fn community(community_id: Option<i64>, chats: &[tl::enums::Chat]) -> Value {
    community_id.map_or(Value::Null, |id| community_json(id, chats))
}

/// A share theme, `null` without one.
fn share_theme(
    theme: Option<&tl::enums::ShareTheme>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    theme.map_or(Value::Null, |theme| share_theme_json(theme, users, chats))
}

/// The full-info fields of a user (a private chat or a bot); `user` is its
/// raw user object, when the reply carried it.
pub(crate) fn user_full_info_fields(
    full: &tl::types::UserFull,
    user: Option<&tl::types::User>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Vec<(&'static str, Value)> {
    full_info(vec![
        (
            "business_intro",
            full.business_intro
                .as_ref()
                .map_or(Value::Null, business_intro_json),
        ),
        (
            "business_location",
            full.business_location
                .as_ref()
                .map_or(Value::Null, business_location_json),
        ),
        (
            "business_opening_hours",
            full.business_work_hours
                .as_ref()
                .map_or(Value::Null, business_opening_hours_json),
        ),
        (
            "birthdate",
            full.birthday.as_ref().map_or(Value::Null, birthdate_json),
        ),
        (
            "personal_chat",
            full.personal_channel_id
                .and_then(|id| find_chat(chats, id))
                .map_or(Value::Null, raw_chat_json),
        ),
        (
            "accepted_gift_types",
            accepted_gift_types_json(full.disallowed_gifts.as_ref()),
        ),
        (
            "paid_message_star_count",
            json!(full.send_paid_messages_stars),
        ),
        (
            "rating",
            full.stars_rating.as_ref().map_or(Value::Null, rating_json),
        ),
        (
            "first_profile_audio",
            full.saved_music
                .as_ref()
                .map_or(Value::Null, profile_audio_json),
        ),
        (
            "profile_widget",
            full.bot_profile_widget
                .as_ref()
                .map_or(Value::Null, profile_widget_json),
        ),
        (
            "community",
            community(user.and_then(|u| u.linked_community_id), chats),
        ),
        (
            "ton_wallet_card",
            full.wallet_card
                .as_ref()
                .map_or(Value::Null, |card| ton_wallet_card_json(card, users, chats)),
        ),
        (
            "share_theme",
            share_theme(full.share_theme.as_ref(), users, chats),
        ),
    ])
}

/// The full-info fields of a basic group.
pub(crate) fn chat_full_info_fields(full: &tl::types::ChatFull) -> Vec<(&'static str, Value)> {
    full_info(vec![("max_reaction_count", json!(full.reactions_limit))])
}

/// The full-info fields of a supergroup or channel; `channel` is its raw
/// chat object, when the reply carried it.
pub(crate) fn channel_full_info_fields(
    full: &tl::types::ChannelFull,
    channel: Option<&tl::types::Channel>,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Vec<(&'static str, Value)> {
    let megagroup = channel.is_some_and(|c| c.megagroup);
    let broadcast = channel.is_some_and(|c| c.broadcast);
    // A direct messages chat links to its channel.
    let parent_chat = channel
        .filter(|c| c.monoforum)
        .and_then(|c| c.linked_monoforum_id)
        .and_then(|id| find_chat(chats, id))
        .map_or(Value::Null, raw_chat_json);
    full_info(vec![
        ("max_reaction_count", json!(full.reactions_limit)),
        ("unrestrict_boost_count", json!(full.boosts_unrestrict)),
        (
            "custom_emoji_sticker_set_name",
            full.emojiset.as_ref().map_or(Value::Null, set_name),
        ),
        (
            "has_visible_history",
            json!(megagroup.then_some(!full.hidden_prehistory)),
        ),
        (
            "can_send_paid_media",
            json!((broadcast && full.paid_media_allowed).then_some(true)),
        ),
        (
            "paid_message_star_count",
            json!(full.send_paid_messages_stars),
        ),
        ("parent_chat", parent_chat),
        (
            "guard_bot",
            full.guard_bot_id
                .and_then(|id| find_user(users, id))
                .map_or(Value::Null, raw_user_json),
        ),
        (
            "community",
            community(channel.and_then(|c| c.linked_community_id), chats),
        ),
        (
            "share_theme",
            share_theme(full.share_theme.as_ref(), users, chats),
        ),
    ])
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::tests::{raw_user, tl_channel};

    fn value(fields: &[(&'static str, Value)], key: &str) -> Value {
        fields
            .iter()
            .find(|(k, _)| *k == key)
            .map(|(_, v)| v.clone())
            .unwrap()
    }

    fn notify() -> tl::enums::PeerNotifySettings {
        tl::enums::PeerNotifySettings::Settings(tl::types::PeerNotifySettings {
            show_previews: None,
            silent: None,
            mute_until: None,
            ios_sound: None,
            android_sound: None,
            other_sound: None,
            stories_muted: None,
            stories_hide_sender: None,
            stories_ios_sound: None,
            stories_android_sound: None,
            stories_other_sound: None,
        })
    }

    fn full_user() -> tl::types::UserFull {
        tl::types::UserFull {
            bot_profile_widget: None,
            blocked: false,
            phone_calls_available: false,
            phone_calls_private: false,
            can_pin_message: false,
            has_scheduled: false,
            video_calls_available: false,
            voice_messages_forbidden: false,
            translations_disabled: false,
            stories_pinned_available: false,
            blocked_my_stories_from: false,
            wallpaper_overridden: false,
            contact_require_premium: false,
            read_dates_private: false,
            sponsored_enabled: false,
            can_view_revenue: false,
            bot_can_manage_emoji_status: false,
            display_gifts_button: false,
            noforwards_my_enabled: false,
            noforwards_peer_enabled: false,
            unofficial_security_risk: false,
            id: 0,
            about: None,
            settings: tl::enums::PeerSettings::Settings(tl::types::PeerSettings {
                spam: false,
                bot_inviter_id: None,
                bot_owner_id: None,
                report_spam: false,
                add_contact: false,
                block_contact: false,
                share_contact: false,
                need_contacts_exception: false,
                report_geo: false,
                autoarchived: false,
                invite_members: false,
                request_chat_broadcast: false,
                business_bot_paused: false,
                business_bot_can_reply: false,
                geo_distance: None,
                request_chat_title: None,
                request_chat_date: None,
                business_bot_id: None,
                business_bot_manage_url: None,
                charge_paid_message_stars: None,
                registration_month: None,
                phone_country: None,
                name_change_date: None,
                photo_change_date: None,
            }),
            personal_photo: None,
            profile_photo: None,
            fallback_photo: None,
            notify_settings: notify(),
            bot_info: None,
            pinned_msg_id: None,
            common_chats_count: 0,
            folder_id: None,
            ttl_period: None,
            theme: None,
            private_forward_name: None,
            bot_group_admin_rights: None,
            bot_broadcast_admin_rights: None,
            wallpaper: None,
            stories: None,
            business_work_hours: None,
            business_location: None,
            business_greeting_message: None,
            business_away_message: None,
            business_intro: None,
            birthday: None,
            personal_channel_id: None,
            personal_channel_message: None,
            stargifts_count: None,
            starref_program: None,
            bot_verification: None,
            send_paid_messages_stars: None,
            disallowed_gifts: None,
            stars_rating: None,
            stars_my_pending_rating: None,
            stars_my_pending_rating_date: None,
            main_tab: None,
            saved_music: None,
            note: None,
            bot_manager_id: None,
            wallet_card: None,
            share_theme: None,
        }
    }

    fn full_channel() -> tl::types::ChannelFull {
        tl::types::ChannelFull {
            can_view_participants: false,
            can_set_username: false,
            can_set_stickers: false,
            hidden_prehistory: true,
            can_set_location: false,
            has_scheduled: false,
            can_view_stats: false,
            blocked: false,
            can_delete_channel: false,
            antispam: false,
            participants_hidden: false,
            translations_disabled: false,
            stories_pinned_available: false,
            view_forum_as_messages: false,
            restricted_sponsored: false,
            can_view_revenue: false,
            paid_media_allowed: false,
            can_view_stars_revenue: false,
            paid_reactions_available: false,
            stargifts_available: false,
            paid_messages_available: false,
            has_welcome_messages: false,
            id: 0,
            about: String::new(),
            participants_count: None,
            admins_count: None,
            kicked_count: None,
            banned_count: None,
            online_count: None,
            read_inbox_max_id: 0,
            read_outbox_max_id: 0,
            unread_count: 0,
            chat_photo: tl::enums::Photo::Empty(tl::types::PhotoEmpty { id: 0 }),
            notify_settings: notify(),
            exported_invite: None,
            bot_info: Vec::new(),
            migrated_from_chat_id: None,
            migrated_from_max_id: None,
            pinned_msg_id: None,
            stickerset: None,
            available_min_id: None,
            folder_id: None,
            linked_chat_id: None,
            location: None,
            slowmode_seconds: None,
            slowmode_next_send_date: None,
            stats_dc: None,
            pts: 0,
            call: None,
            ttl_period: None,
            pending_suggestions: None,
            groupcall_default_join_as: None,
            theme_emoticon: None,
            requests_pending: None,
            recent_requesters: None,
            default_send_as: None,
            available_reactions: None,
            reactions_limit: Some(3),
            stories: None,
            wallpaper: None,
            boosts_applied: None,
            boosts_unrestrict: Some(4),
            emojiset: None,
            bot_verification: None,
            stargifts_count: None,
            send_paid_messages_stars: Some(50),
            main_tab: None,
            guard_bot_id: Some(42),
            share_theme: None,
        }
    }

    #[test]
    fn channel_details_come_from_the_full_channel() {
        let tl::enums::Chat::Channel(mut dm) = tl_channel(20, "News DMs", true) else {
            unreachable!("tl_channel builds a channel")
        };
        dm.monoforum = true;
        dm.linked_monoforum_id = Some(10);
        let chats = [tl_channel(10, "News", false)];
        let full = full_channel();
        let fields = channel_full_info_fields(&full, Some(&dm), &[raw_user(None)], &chats);
        assert_eq!(fields.len(), FULL_INFO_KEYS.len());
        assert_eq!(value(&fields, "max_reaction_count"), 3);
        assert_eq!(value(&fields, "unrestrict_boost_count"), 4);
        assert_eq!(value(&fields, "has_visible_history"), false);
        assert_eq!(value(&fields, "paid_message_star_count"), 50);
        assert_eq!(value(&fields, "parent_chat")["id"], -1000000000010_i64);
        assert_eq!(value(&fields, "guard_bot")["id"], 42);
        // a supergroup: paid media are for channels
        assert!(value(&fields, "can_send_paid_media").is_null());
        assert!(value(&fields, "birthdate").is_null());
    }

    #[test]
    fn user_details_come_from_the_full_user() {
        let mut full = full_user();
        full.birthday = Some(tl::enums::Birthday::Birthday(tl::types::Birthday {
            day: 2,
            month: 3,
            year: None,
        }));
        full.business_intro = Some(tl::enums::BusinessIntro::Intro(tl::types::BusinessIntro {
            title: "Hi".into(),
            description: String::new(),
            sticker: None,
        }));
        full.business_location = Some(tl::enums::BusinessLocation::Location(
            tl::types::BusinessLocation {
                geo_point: None,
                address: "Main St".into(),
            },
        ));
        full.business_work_hours = Some(tl::enums::BusinessWorkHours::Hours(
            tl::types::BusinessWorkHours {
                open_now: true,
                timezone_id: "Europe/Rome".into(),
                weekly_open: vec![tl::enums::BusinessWeeklyOpen::Open(
                    tl::types::BusinessWeeklyOpen {
                        start_minute: 540,
                        end_minute: 1020,
                    },
                )],
            },
        ));
        full.disallowed_gifts = Some(tl::enums::DisallowedGiftsSettings::Settings(
            tl::types::DisallowedGiftsSettings {
                disallow_unlimited_stargifts: false,
                disallow_limited_stargifts: true,
                disallow_unique_stargifts: false,
                disallow_premium_gifts: false,
                disallow_stargifts_from_channels: false,
            },
        ));
        full.stars_rating = Some(tl::enums::StarsRating::Rating(tl::types::StarsRating {
            level: 2,
            current_level_stars: 100,
            stars: 150,
            next_level_stars: Some(300),
        }));
        full.personal_channel_id = Some(10);
        let fields = user_full_info_fields(&full, None, &[], &[tl_channel(10, "Blog", false)]);
        assert_eq!(
            value(&fields, "birthdate"),
            json!({"day": 2, "month": 3, "year": null})
        );
        assert_eq!(value(&fields, "business_intro")["title"], "Hi");
        assert!(value(&fields, "business_intro")["message"].is_null());
        assert_eq!(value(&fields, "business_location")["address"], "Main St");
        assert_eq!(
            value(&fields, "business_opening_hours"),
            json!({"time_zone_name": "Europe/Rome",
                   "opening_hours": [{"opening_minute": 540, "closing_minute": 1020}]})
        );
        assert_eq!(
            value(&fields, "accepted_gift_types")["limited_gifts"],
            false
        );
        assert_eq!(value(&fields, "accepted_gift_types")["unique_gifts"], true);
        assert_eq!(value(&fields, "rating")["rating"], 150);
        assert_eq!(value(&fields, "personal_chat")["title"], "Blog");
        assert!(value(&fields, "first_profile_audio").is_null());
        assert!(value(&fields, "profile_widget").is_null());

        let plain = user_full_info_fields(&full_user(), None, &[], &[]);
        assert_eq!(
            value(&plain, "accepted_gift_types")["premium_subscription"],
            true
        );
        assert!(value(&plain, "birthdate").is_null());
    }

    #[test]
    fn bots_carry_their_profile_widget() {
        let mut full = full_user();
        full.bot_profile_widget = Some(tl::enums::BotProfileWidget::Widget(
            tl::types::BotProfileWidget {
                can_query: true,
                background_query: false,
                payload: widgets::tests::gzipped("<b>hi</b>"),
                public_data: Some("{}".into()),
                public_data_hash: Some(1),
                chat_data: None,
            },
        ));
        let fields = user_full_info_fields(&full, None, &[], &[]);
        assert_eq!(
            value(&fields, "profile_widget"),
            json!({"html": "<b>hi</b>", "public_data": "{}", "chat_data": "",
                   "can_send_queries": true, "can_send_background_queries": false})
        );
    }

    #[test]
    fn communities_wallet_cards_and_share_themes() {
        let tl::enums::User::User(mut user) = raw_user(None) else {
            unreachable!("raw_user builds a user")
        };
        user.linked_community_id = Some(77);
        let hub = tl::enums::Chat::CommunityForbidden(tl::types::CommunityForbidden {
            id: 77,
            access_hash: None,
            title: "Hub".into(),
        });
        let mut full = full_user();
        full.share_theme = Some(tl::enums::ShareTheme::EmojiBackdrop(
            tl::types::ShareThemeEmojiBackdrop {
                backdrop_id: None,
                emojis: None,
            },
        ));
        full.wallet_card = Some(tl::enums::wallet::Card::Card(tl::types::wallet::Card {
            stickers: None,
            bg_nft_item: None,
            address: "UQwallet".into(),
            balance: 5,
        }));
        let fields = user_full_info_fields(&full, Some(&user), &[], std::slice::from_ref(&hub));
        assert_eq!(
            value(&fields, "community"),
            json!({"id": 77, "name": "Hub"})
        );
        assert_eq!(value(&fields, "share_theme")["type"], "emoji");
        assert_eq!(value(&fields, "share_theme")["emojis"], json!([]));
        assert_eq!(value(&fields, "ton_wallet_card")["amount"], "5");
        assert_eq!(value(&fields, "ton_wallet_card")["stickers"], json!([]));

        let plain = user_full_info_fields(&full_user(), None, &[], &[]);
        assert!(value(&plain, "community").is_null());
        assert!(value(&plain, "share_theme").is_null());
        assert!(value(&plain, "ton_wallet_card").is_null());

        let tl::enums::Chat::Channel(mut channel) = tl_channel(10, "News", true) else {
            unreachable!("tl_channel builds a channel")
        };
        channel.linked_community_id = Some(77);
        let fields = channel_full_info_fields(&full_channel(), Some(&channel), &[], &[hub]);
        assert_eq!(value(&fields, "community")["name"], "Hub");
        assert!(value(&fields, "ton_wallet_card").is_null());
    }

    #[test]
    fn profile_audios_keep_audios_only() {
        use crate::convert::tests::tl_document;
        let document = |attribute| match tl_document(vec![attribute]) {
            tl::enums::MessageMedia::Document(media) => media.document.unwrap(),
            _ => unreachable!(),
        };
        let audio = |voice| {
            tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
                voice,
                duration: 30,
                title: Some("Song".into()),
                performer: Some("Band".into()),
                waveform: None,
            })
        };
        let reply = tl::enums::users::SavedMusic::Music(tl::types::users::SavedMusic {
            count: 7,
            documents: vec![document(audio(false)), document(audio(true))],
        });
        let value = profile_audios_json(&reply);
        assert_eq!(value["total_count"], 7);
        assert_eq!(value["audios"].as_array().unwrap().len(), 1);
        assert_eq!(value["audios"][0]["title"], "Song");

        let not_modified =
            tl::enums::users::SavedMusic::NotModified(tl::types::users::SavedMusicNotModified {
                count: 3,
            });
        assert_eq!(
            profile_audios_json(&not_modified),
            json!({"total_count": 3, "audios": []})
        );
    }
}
