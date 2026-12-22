//! Unit tests for the schema conversions.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

#[test]
fn login_url_buttons_keep_their_login_fields() {
    let button = tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
        style: None,
        text: "log in".into(),
        r#type: tl::enums::InlineButtonType::UrlAuth(tl::types::InlineButtonTypeUrlAuth {
            fwd_text: Some("fw".into()),
            url: "https://l".into(),
            button_id: 7,
        }),
    });
    assert_eq!(
        inline_button_json(&button),
        json!({"text": "log in",
               "login_url": {"url": "https://l", "forward_text": "fw", "button_id": 7}})
    );
}

#[test]
fn messages_carry_their_effect() {
    let mut message = bare_message(4, 42, "boom", false);
    message.effect = Some(5_104_841_245_755_180_586);
    let raw = tl::enums::Message::Message(message);
    assert_eq!(
        raw_message_json(&raw, &[], &[])["effect_id"],
        5_104_841_245_755_180_586_i64
    );
    let plain = tl::enums::Message::Message(bare_message(4, 42, "plain", false));
    assert!(raw_message_json(&plain, &[], &[])["effect_id"].is_null());
}

#[test]
fn messages_carry_their_sender_details() {
    let mut message = bare_message(4, 42, "hi", false);
    message.from_boosts_applied = Some(3);
    message.from_rank = Some("mod".into());
    message.offline = true;
    message.paid_message_stars = Some(10);
    message.paid_suggested_post_ton = true;
    message.via_business_bot_id = Some(77);
    let value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    assert_eq!(value["sender_boost_count"], 3);
    assert_eq!(value["sender_tag"], "mod");
    assert_eq!(value["is_from_offline"], true);
    assert_eq!(value["paid_star_count"], 10);
    assert_eq!(value["is_paid_post"], true);
    assert_eq!(value["sender_business_bot"]["id"], 77);

    let value = raw_message_json(
        &tl::enums::Message::Message(bare_message(4, 42, "hi", false)),
        &[],
        &[],
    );
    assert!(value["sender_boost_count"].is_null() && value["sender_business_bot"].is_null());
    assert_eq!(value["is_paid_post"], false);
}

#[test]
fn guest_bot_replies_name_their_caller() {
    let mut message = bare_message(4, 42, "hi", true);
    message.guestchat_via_from = Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 9 }));
    let value = raw_message_json(&tl::enums::Message::Message(message.clone()), &[], &[]);
    assert_eq!(value["guest_bot_caller_user"]["id"], 9);
    assert!(value["guest_bot_caller_chat"].is_null());

    message.guestchat_via_from = Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
        channel_id: 5,
    }));
    let value = raw_message_json(&tl::enums::Message::Message(message), &[], &[]);
    assert!(value["guest_bot_caller_user"].is_null());
    assert_eq!(value["guest_bot_caller_chat"]["id"], -1000000000005_i64);

    let plain = raw_message_json(
        &tl::enums::Message::Message(bare_message(4, 42, "hi", false)),
        &[],
        &[],
    );
    assert!(plain["guest_bot_caller_user"].is_null() && plain["guest_bot_caller_chat"].is_null());
}

#[test]
fn inverted_media_shows_the_caption_above_unless_it_is_a_link_preview() {
    let mut message = bare_message(4, 42, "caption", false);
    message.invert_media = true;
    let raw = tl::enums::Message::Message(message.clone());
    assert_eq!(
        raw_message_json(&raw, &[], &[])["show_caption_above_media"],
        true
    );

    message.media = Some(tl::enums::MessageMedia::WebPage(
        tl::types::MessageMediaWebPage {
            force_large_media: false,
            force_small_media: false,
            manual: false,
            safe: false,
            webpage: tl::enums::WebPage::Empty(tl::types::WebPageEmpty { id: 1, url: None }),
        },
    ));
    let raw = tl::enums::Message::Message(message);
    let value = raw_message_json(&raw, &[], &[]);
    assert_eq!(value["show_caption_above_media"], false);
    // the flag places the preview instead
    assert_eq!(
        value["link_preview_options"],
        json!({
            "is_disabled": false,
            "url": null,
            "prefer_small_media": false,
            "prefer_large_media": false,
            "show_above_text": true,
        })
    );
}

#[test]
fn referenced_users_resolve_from_the_lists_given() {
    let mut message = bare_message(4, 42, "fwd", false);
    message.fwd_from = Some(tl::enums::MessageFwdHeader::Header(
        tl::types::MessageFwdHeader {
            imported: false,
            saved_out: false,
            from_id: Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
            from_name: None,
            date: 7,
            channel_post: None,
            post_author: None,
            saved_from_peer: None,
            saved_from_msg_id: None,
            saved_from_id: None,
            saved_from_name: None,
            saved_date: None,
            psa_type: None,
        },
    ));
    message.via_bot_id = Some(42);
    let raw = tl::enums::Message::Message(message);

    let users = [raw_user(None)];
    let resolved = raw_message_json(&raw, &users, &[]);
    assert_eq!(resolved["forward_from"]["first_name"], "Alice");
    assert_eq!(resolved["via_bot"]["first_name"], "Alice");

    // without the lists, only the ids are known
    let bare = raw_message_json(&raw, &[], &[]);
    assert_eq!(bare["forward_from"]["id"], 42);
    assert!(bare["forward_from"]["first_name"].is_null());
}

#[test]
fn scheduled_messages_reach_message_handlers_marked() {
    let update = tl::enums::Update::NewScheduledMessage(tl::types::UpdateNewScheduledMessage {
        message: tl::enums::Message::Message(bare_message(4, 42, "later", true)),
    });
    let envelope = raw_update_json(&update, &[], &[]);
    assert_eq!(envelope["type"], "new_message");
    assert_eq!(envelope["message"]["scheduled"], true);
    assert_eq!(envelope["message"]["id"], 4);
}

fn avatar_photo(dc_id: i32) -> tl::enums::UserProfilePhoto {
    tl::enums::UserProfilePhoto::Photo(tl::types::UserProfilePhoto {
        has_video: false,
        personal: false,
        photo_id: 0x1234,
        stripped_thumb: None,
        dc_id,
    })
}

pub(crate) fn raw_user(photo: Option<tl::enums::UserProfilePhoto>) -> tl::enums::User {
    tl::enums::User::User(tl::types::User {
        is_self: false,
        contact: false,
        mutual_contact: false,
        deleted: false,
        bot: false,
        bot_chat_history: false,
        bot_nochats: false,
        verified: false,
        restricted: false,
        min: false,
        bot_inline_geo: false,
        support: false,
        scam: false,
        apply_min_photo: false,
        fake: false,
        bot_attach_menu: false,
        premium: false,
        attach_menu_enabled: false,
        bot_can_edit: false,
        close_friend: false,
        stories_hidden: false,
        stories_unavailable: false,
        contact_require_premium: false,
        bot_business: false,
        bot_has_main_app: false,
        bot_forum_view: false,
        bot_forum_can_manage_topics: false,
        bot_can_manage_bots: false,
        bot_guestchat: false,
        bot_guard: false,
        bot_forum_sidebar: false,
        id: 42,
        access_hash: None,
        first_name: Some("Alice".to_string()),
        last_name: None,
        username: Some("alice".to_string()),
        phone: None,
        photo,
        status: None,
        bot_info_version: None,
        restriction_reason: None,
        bot_inline_placeholder: None,
        lang_code: None,
        emoji_status: None,
        usernames: None,
        stories_max_id: None,
        color: None,
        profile_color: None,
        bot_active_users: None,
        bot_verification_icon: None,
        send_paid_messages_stars: None,
        linked_community_id: None,
    })
}

/// Users carry Pyrogram's profile fields; bots have no status.
#[test]
fn raw_users_carry_profile_fields() {
    let mut user = raw_user(Some(avatar_photo(4)));
    if let tl::enums::User::User(u) = &mut user {
        u.premium = true;
        u.phone = Some("123".into());
        u.access_hash = Some(77);
        u.status = Some(tl::enums::UserStatus::Offline(
            tl::types::UserStatusOffline { was_online: 5 },
        ));
    }
    let value = raw_user_json(&user);
    assert_eq!(value["is_premium"], true);
    assert_eq!(value["phone_number"], "123");
    assert_eq!(value["status"], "offline");
    assert_eq!(value["last_online_date"], 5);
    assert_eq!(
        value["photo"]["big_file_id"],
        crate::file_id::pack_chat_photo_file_id(0x1234, 4, 42, 77, true)
    );
    assert!(value["restrictions"].is_null());

    if let tl::enums::User::User(u) = &mut user {
        u.bot = true;
    }
    assert!(raw_user_json(&user)["status"].is_null());
}

/// `dc_id` is the profile photo's DC, `null` without a photo.
#[test]
fn raw_user_dc_id_comes_from_the_avatar() {
    assert_eq!(
        raw_user_json(&raw_user(Some(avatar_photo(4)))).pointer("/dc_id"),
        Some(&json!(4))
    );
    assert_eq!(
        raw_user_json(&raw_user(Some(tl::enums::UserProfilePhoto::Empty))).pointer("/dc_id"),
        Some(&Value::Null)
    );
    assert_eq!(
        raw_user_json(&raw_user(None)).pointer("/dc_id"),
        Some(&Value::Null)
    );
    assert_eq!(
        raw_user_json(&tl::enums::User::Empty(tl::types::UserEmpty { id: 1 })).pointer("/dc_id"),
        Some(&Value::Null)
    );
}

pub(crate) fn tl_group(id: i64, title: &str) -> tl::enums::Chat {
    tl::enums::Chat::Chat(tl::types::Chat {
        creator: false,
        left: false,
        deactivated: false,
        call_active: false,
        call_not_empty: false,
        noforwards: false,
        id,
        title: title.to_string(),
        photo: tl::enums::ChatPhoto::Empty,
        participants_count: 2,
        date: 0,
        version: 0,
        migrated_to: None,
        admin_rights: None,
        default_banned_rights: None,
    })
}

pub(crate) fn tl_channel(id: i64, title: &str, megagroup: bool) -> tl::enums::Chat {
    tl::enums::Chat::Channel(tl::types::Channel {
        creator: false,
        left: false,
        broadcast: !megagroup,
        verified: false,
        megagroup,
        restricted: false,
        signatures: false,
        min: false,
        scam: false,
        has_link: false,
        has_geo: false,
        slowmode_enabled: false,
        call_active: false,
        call_not_empty: false,
        fake: false,
        gigagroup: false,
        noforwards: false,
        join_to_send: false,
        join_request: false,
        forum: false,
        stories_hidden: false,
        stories_hidden_min: false,
        stories_unavailable: false,
        signature_profiles: false,
        autotranslation: false,
        broadcast_messages_allowed: false,
        monoforum: false,
        forum_tabs: false,
        in_news: false,
        forum_sidebar: false,
        id,
        access_hash: None,
        title: title.to_string(),
        username: None,
        photo: tl::enums::ChatPhoto::Empty,
        date: 0,
        restriction_reason: None,
        admin_rights: None,
        banned_rights: None,
        default_banned_rights: None,
        participants_count: None,
        usernames: None,
        stories_max_id: None,
        color: None,
        profile_color: None,
        emoji_status: None,
        level: None,
        subscription_until_date: None,
        bot_verification_icon: None,
        send_paid_messages_stars: None,
        linked_monoforum_id: None,
        linked_community_id: None,
        pinned_msg_id: None,
    })
}

pub(crate) fn tl_message(
    id: i32,
    text: &str,
    peer: tl::enums::Peer,
    from_id: Option<tl::enums::Peer>,
    out: bool,
) -> tl::enums::Message {
    tl::enums::Message::Message(tl::types::Message {
        out,
        mentioned: false,
        media_unread: false,
        silent: false,
        post: false,
        from_scheduled: false,
        legacy: false,
        edit_hide: false,
        pinned: false,
        noforwards: false,
        invert_media: false,
        offline: false,
        video_processing_pending: false,
        paid_suggested_post_stars: false,
        paid_suggested_post_ton: false,
        id,
        from_id,
        from_boosts_applied: None,
        from_rank: None,
        peer_id: peer,
        saved_peer_id: None,
        fwd_from: None,
        via_bot_id: None,
        via_business_bot_id: None,
        guestchat_via_from: None,
        reply_to: None,
        date: 60,
        message: text.to_string(),
        media: None,
        reply_markup: None,
        entities: None,
        views: None,
        forwards: None,
        replies: None,
        edit_date: None,
        post_author: None,
        grouped_id: None,
        reactions: None,
        restriction_reason: None,
        ttl_period: None,
        quick_reply_shortcut_id: None,
        effect: None,
        factcheck: None,
        report_delivery_until_date: None,
        paid_message_stars: None,
        suggested_post: None,
        schedule_repeat_period: None,
        summary_from_language: None,
        rich_message: None,
    })
}

fn edit_envelope(
    message: tl::enums::Message,
    users: Vec<tl::enums::User>,
    chats: Vec<tl::enums::Chat>,
    channel: bool,
) -> tl::enums::Updates {
    let update = if channel {
        tl::enums::Update::EditChannelMessage(tl::types::UpdateEditChannelMessage {
            message,
            pts: 1,
            pts_count: 1,
        })
    } else {
        tl::enums::Update::EditMessage(tl::types::UpdateEditMessage {
            message,
            pts: 1,
            pts_count: 1,
        })
    };
    tl::enums::Updates::Updates(tl::types::Updates {
        updates: vec![update],
        users,
        chats,
        date: 0,
        seq: 0,
    })
}

/// The chat and sender a caller already has replace the lists' ones, and one
/// it lacks is still looked up.
#[test]
fn known_peers_replace_the_ones_in_the_lists() {
    let raw = tl_message(
        1,
        "hi",
        tl::types::PeerChat { chat_id: 5 }.into(),
        Some(tl::types::PeerUser { user_id: 42 }.into()),
        false,
    );
    let (users, chats) = ([raw_user(None)], [tl_group(5, "Listed")]);
    let listed = raw_message_json(&raw, &users, &chats);

    let known = KnownPeers {
        chat: Some(json!({"id": -5, "title": "Known"})),
        sender: None,
    };
    let value = raw_message_json_with(&raw, &users, &chats, known);
    assert_eq!(value["chat"]["title"], "Known");
    assert_eq!(value["from_user"], listed["from_user"]);

    let known = KnownPeers {
        chat: None,
        sender: Some((Value::Null, json!({"id": -5}))),
    };
    let value = raw_message_json_with(&raw, &users, &chats, known);
    assert_eq!(value["chat"], listed["chat"]);
    assert!(value["from_user"].is_null());
    assert_eq!(value["sender_chat"]["id"], -5);
}

/// A user chat is typed `private` or `bot`.
#[test]
fn raw_user_chat_json_marks_the_id_and_types_the_user() {
    let value = raw_user_chat_json(&raw_user(None));
    assert_eq!(value.pointer("/id"), Some(&json!(42)));
    assert_eq!(value.pointer("/type"), Some(&json!("private")));
    assert_eq!(value.pointer("/first_name"), Some(&json!("Alice")));
    assert_eq!(value.pointer("/last_name"), Some(&Value::Null));

    let mut bot = raw_user(None);
    let tl::enums::User::User(u) = &mut bot else {
        unreachable!()
    };
    u.bot = true;
    assert_eq!(
        raw_user_chat_json(&bot).pointer("/type"),
        Some(&json!("bot"))
    );
}

/// Basic groups are `group`; channels are `channel` or `supergroup` by
/// the megagroup flag. Ids are marked.
#[test]
fn raw_chat_json_types_groups_channels_and_supergroups() {
    assert_eq!(
        raw_chat_json(&tl_group(7, "Pals")).pointer("/id"),
        Some(&json!(-7))
    );
    assert_eq!(
        raw_chat_json(&tl_group(7, "Pals")).pointer("/type"),
        Some(&json!("group"))
    );
    let supergroup = raw_chat_json(&tl_channel(7, "Team", true));
    assert_eq!(supergroup.pointer("/id"), Some(&json!(-1000000000007i64)));
    assert_eq!(supergroup.pointer("/type"), Some(&json!("supergroup")));
    assert_eq!(
        raw_chat_json(&tl_channel(9, "News", false)).pointer("/type"),
        Some(&json!("channel"))
    );
}

/// Forums are marked; other chats leave `is_forum` null, not false.
#[test]
fn raw_chat_json_marks_forums() {
    assert_eq!(
        raw_chat_json(&tl_channel(7, "Team", true)).pointer("/is_forum"),
        Some(&Value::Null)
    );
    let tl::enums::Chat::Channel(mut forum) = tl_channel(7, "Team", true) else {
        unreachable!("tl_channel builds a channel")
    };
    forum.forum = true;
    assert_eq!(
        raw_chat_json(&tl::enums::Chat::Channel(forum)).pointer("/is_forum"),
        Some(&json!(true))
    );
}

/// The edited message comes out with marked ids, the chat typed from the
/// reply's chat list and the sender as `from_user`.
#[test]
fn edited_message_json_extracts_the_edited_message() {
    let users = vec![raw_user(None)];
    let chats = vec![tl_channel(7, "Team", true)];
    let message = tl_message(
        5,
        "v2",
        tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
        Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
        true,
    );

    let value = edited_message_json(
        &edit_envelope(message, users, chats, true),
        -1000000000007,
        5,
        "v2",
    );
    assert_eq!(value.pointer("/id"), Some(&json!(5)));
    assert_eq!(value.pointer("/text"), Some(&json!("v2")));
    assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
    assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
    assert_eq!(value.pointer("/from_user/id"), Some(&json!(42)));
}

/// Private chats and basic groups route through the envelope's user /
/// chat lists the same way.
#[test]
fn edited_message_json_marks_private_chats_and_groups() {
    let value = edited_message_json(
        &edit_envelope(
            tl_message(
                3,
                "v2",
                tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
                true,
            ),
            vec![raw_user(None)],
            vec![],
            false,
        ),
        42,
        3,
        "v2",
    );
    assert_eq!(value.pointer("/chat/id"), Some(&json!(42)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("private")));

    let group = edited_message_json(
        &edit_envelope(
            tl_message(
                4,
                "v2",
                tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: 7 }),
                Some(tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: 7 })),
                true,
            ),
            vec![],
            vec![tl_group(7, "Pals")],
            false,
        ),
        -7,
        4,
        "v2",
    );
    // anonymous group admin: sender goes to `sender_chat`
    assert_eq!(group.pointer("/from_user"), Some(&Value::Null));
    assert_eq!(group.pointer("/sender_chat/type"), Some(&json!("group")));
    assert_eq!(group.pointer("/chat/id"), Some(&json!(-7)));
}

/// A reply without the edited message falls back to the call arguments.
#[test]
fn edited_message_json_falls_back_to_the_call_arguments() {
    let value = edited_message_json(&tl::enums::Updates::TooLong, -100123, 9, "v3");
    assert_eq!(value.pointer("/id"), Some(&json!(9)));
    assert_eq!(value.pointer("/text"), Some(&json!("v3")));
    assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
    assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
}

/// Text vs caption routing.
#[test]
fn raw_message_json_keeps_the_text_caption_contract() {
    let mut media = tl_message(
        5,
        "a photo",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut media else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Empty);
    // messageMediaEmpty is no media.
    assert_eq!(
        raw_message_json(&media, &[], &[]).pointer("/text"),
        Some(&json!("a photo"))
    );

    let tl::enums::Message::Message(m) = &mut media else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
        value: 3,
        emoticon: "🎲".into(),
        game_outcome: None,
    }));
    let with_media = raw_message_json(&media, &[], &[]);
    assert_eq!(with_media.pointer("/text"), Some(&Value::Null));
    assert_eq!(with_media.pointer("/caption"), Some(&json!("a photo")));
    assert_eq!(with_media.pointer("/media"), Some(&json!("dice")));

    // Media Pyrogram has no type for counts as none.
    let tl::enums::Message::Message(m) = &mut media else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Unsupported);
    let unknown = raw_message_json(&media, &[], &[]);
    assert_eq!(unknown.pointer("/text"), Some(&json!("a photo")));
    assert_eq!(unknown.pointer("/caption"), Some(&Value::Null));
    assert_eq!(unknown.pointer("/media"), Some(&json!(false)));
}

fn web_page_media(webpage: tl::enums::WebPage) -> tl::enums::MessageMedia {
    tl::enums::MessageMedia::WebPage(tl::types::MessageMediaWebPage {
        force_large_media: false,
        force_small_media: false,
        manual: false,
        safe: true,
        webpage,
    })
}

/// A link preview keeps the message a text (so `filters.text` matches)
/// and fills `web_page`; a pending preview is no media.
#[test]
fn link_previews_keep_the_message_a_text() {
    let mut message = tl_message(
        5,
        "see https://example.com",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(web_page_media(tl::enums::WebPage::Page(
        tl::types::WebPage {
            has_large_media: false,
            video_cover_photo: false,
            id: 77,
            url: "https://example.com/".into(),
            display_url: "example.com".into(),
            hash: 0,
            r#type: Some("article".into()),
            site_name: Some("Example".into()),
            title: Some("Example Domain".into()),
            description: None,
            photo: None,
            embed_url: None,
            embed_type: None,
            embed_width: None,
            embed_height: None,
            duration: None,
            author: None,
            document: None,
            cached_page: None,
            attributes: None,
        },
    )));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(
        value.pointer("/text"),
        Some(&json!("see https://example.com"))
    );
    assert_eq!(value.pointer("/caption"), Some(&Value::Null));
    assert_eq!(value.pointer("/media"), Some(&json!("web_page")));
    assert_eq!(value.pointer("/web_page/id"), Some(&json!("77")));
    assert_eq!(
        value.pointer("/web_page/title"),
        Some(&json!("Example Domain"))
    );

    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(web_page_media(tl::enums::WebPage::Pending(
        tl::types::WebPagePending {
            id: 77,
            url: None,
            date: 0,
        },
    )));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(
        value.pointer("/text"),
        Some(&json!("see https://example.com"))
    );
    assert_eq!(value.pointer("/media"), Some(&json!(false)));
    assert_eq!(value.pointer("/web_page"), Some(&Value::Null));
}

fn inline_button(
    text: &str,
    r#type: tl::enums::InlineButtonType,
) -> tl::enums::KeyboardInlineButton {
    tl::enums::KeyboardInlineButton::Button(tl::types::KeyboardInlineButton {
        style: None,
        text: text.to_string(),
        r#type,
    })
}

/// A message's inline keyboard is converted; no markup stays `None`.
#[test]
fn raw_message_json_carries_the_inline_keyboard() {
    let mut message = tl_message(
        5,
        "hi",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.reply_markup = Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(
        tl::types::ReplyInlineMarkup {
            force_reply: false,
            rows: vec![tl::enums::KeyboardInlineButtonRow::Row(
                tl::types::KeyboardInlineButtonRow {
                    buttons: vec![
                        inline_button(
                            "A",
                            tl::enums::InlineButtonType::Callback(
                                tl::types::InlineButtonTypeCallback {
                                    requires_password: false,
                                    data: b"a".to_vec(),
                                },
                            ),
                        ),
                        inline_button(
                            "B",
                            tl::enums::InlineButtonType::Url(tl::types::InlineButtonTypeUrl {
                                url: "https://x".to_string(),
                            }),
                        ),
                    ],
                },
            )],
        },
    ));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(
        value.pointer("/reply_markup/inline_keyboard"),
        Some(&json!([
            [{"text": "A", "callback_data": "a"}, {"text": "B", "url": "https://x"}]
        ]))
    );

    let plain = tl_message(
        6,
        "hi",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    assert_eq!(
        raw_message_json(&plain, &[], &[]).pointer("/reply_markup"),
        Some(&Value::Null)
    );
}

/// A deleted message (`messageEmpty`) is just its id and `empty`.
#[test]
fn raw_message_json_marks_deleted_messages_empty() {
    let value = raw_message_json(
        &tl::enums::Message::Empty(tl::types::MessageEmpty {
            peer_id: None,
            id: 9,
        }),
        &[],
        &[],
    );
    assert_eq!(value.pointer("/id"), Some(&json!(9)));
    assert_eq!(value.pointer("/empty"), Some(&json!(true)));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/chat"), Some(&Value::Null));
}

/// Every `messages.Messages` variant yields its message and peer lists.
#[test]
fn messages_envelope_parts_extracts_the_lists() {
    let message = tl_message(
        5,
        "hello",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
        false,
    );
    let res = tl::enums::messages::Messages::Messages(tl::types::messages::Messages {
        messages: vec![message.clone()],
        topics: Vec::new(),
        chats: Vec::new(),
        users: vec![raw_user(None)],
    });
    let (messages, users, chats) = messages_envelope_parts(&res);
    assert_eq!(messages.len(), 1);
    assert_eq!(users.len(), 1);
    assert!(chats.is_empty());
    // The messages convert with the reply's peers.
    let value = raw_message_json(&messages[0], users, chats);
    assert_eq!(value.pointer("/id"), Some(&json!(5)));
    assert_eq!(value.pointer("/chat/id"), Some(&json!(42)));

    let slice = tl::enums::messages::Messages::Slice(tl::types::messages::MessagesSlice {
        inexact: false,
        count: 1,
        next_rate: None,
        offset_id_offset: None,
        search_flood: None,
        messages: vec![message],
        topics: Vec::new(),
        chats: Vec::new(),
        users: Vec::new(),
    });
    assert_eq!(messages_envelope_parts(&slice).0.len(), 1);

    let not_modified =
        tl::enums::messages::Messages::NotModified(tl::types::messages::MessagesNotModified {
            count: 0,
        });
    let (messages, users, chats) = messages_envelope_parts(&not_modified);
    assert!(messages.is_empty() && users.is_empty() && chats.is_empty());
}

fn new_message_envelope(
    messages: Vec<tl::enums::Message>,
    users: Vec<tl::enums::User>,
    chats: Vec<tl::enums::Chat>,
    channel: bool,
    random_ids: &[i64],
) -> tl::enums::Updates {
    let mut updates = Vec::new();
    // `updateMessageId` binds the random ids to the message ids, in order.
    for (random_id, message) in random_ids.iter().zip(messages.iter()) {
        updates.push(tl::enums::Update::MessageId(tl::types::UpdateMessageId {
            id: message.id(),
            random_id: *random_id,
        }));
    }
    for message in messages {
        updates.push(if channel {
            tl::enums::Update::NewChannelMessage(tl::types::UpdateNewChannelMessage {
                message,
                pts: 1,
                pts_count: 1,
            })
        } else {
            tl::enums::Update::NewMessage(tl::types::UpdateNewMessage {
                message,
                pts: 1,
                pts_count: 1,
            })
        });
    }
    tl::enums::Updates::Updates(tl::types::Updates {
        updates,
        users,
        chats,
        date: 0,
        seq: 0,
    })
}

/// Group sends echo a full `Updates`: the chat is typed from its chat
/// list and the sender is `from_user`.
#[test]
fn sent_message_json_extracts_the_sent_message() {
    let message = tl_message(
        5,
        "hello",
        tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
        Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
        true,
    );
    let value = sent_message_json(
        &new_message_envelope(
            vec![message],
            vec![raw_user(None)],
            vec![tl_channel(7, "Team", true)],
            true,
            &[77],
        ),
        -1000000000007,
        "hello",
        None,
        77,
        None,
    );
    assert_eq!(value.pointer("/id"), Some(&json!(5)));
    assert_eq!(value.pointer("/text"), Some(&json!("hello")));
    assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
    assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
    assert_eq!(value.pointer("/from_user/id"), Some(&json!(42)));
}

/// With several messages echoed, the one `updateMessageId` binds to our
/// `random_id` is returned.
#[test]
fn sent_message_json_binds_ours_by_random_id() {
    let message = |id: i32, text: &str| {
        tl_message(
            id,
            text,
            tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
            None,
            true,
        )
    };
    let value = sent_message_json(
        &new_message_envelope(
            vec![message(3, "first"), message(9, "second")],
            vec![raw_user(None)],
            vec![],
            false,
            &[11, 22],
        ),
        42,
        "second",
        None,
        22,
        None,
    );
    assert_eq!(value.pointer("/id"), Some(&json!(9)));
    assert_eq!(value.pointer("/text"), Some(&json!("second")));
}

/// `updateShortSentMessage`: wire id, date, out and media, the input's
/// text and reply, and a null chat for the caller to fill.
#[test]
fn short_sent_message_json_builds_the_wire_fields() {
    let short = tl::types::UpdateShortSentMessage {
        out: true,
        id: 12,
        pts: 1,
        pts_count: 1,
        date: 60,
        media: None,
        entities: None,
        ttl_period: None,
    };
    let value = short_sent_message_json(&short, 42, "hi", Some(3));
    assert_eq!(value.pointer("/id"), Some(&json!(12)));
    assert_eq!(value.pointer("/text"), Some(&json!("hi")));
    assert_eq!(value.pointer("/date"), Some(&json!(60)));
    assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
    assert_eq!(value.pointer("/reply_to_message_id"), Some(&json!(3)));
    assert_eq!(value.pointer("/media"), Some(&json!(false)));
    assert_eq!(value.pointer("/chat"), Some(&Value::Null));

    // With media, the text is the caption.
    let media = tl::types::UpdateShortSentMessage {
        out: true,
        id: 13,
        pts: 1,
        pts_count: 1,
        date: 60,
        media: Some(tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
            value: 3,
            emoticon: "🎲".into(),
            game_outcome: None,
        })),
        entities: None,
        ttl_period: None,
    };
    let value = short_sent_message_json(&media, 42, "a photo", None);
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("a photo")));
    assert_eq!(value.pointer("/media"), Some(&json!("dice")));
}

/// `sent_message_json` handles the short echo too.
#[test]
fn sent_message_json_routes_the_short_sent_echo() {
    let value = sent_message_json(
        &tl::enums::Updates::UpdateShortSentMessage(tl::types::UpdateShortSentMessage {
            out: true,
            id: 12,
            pts: 1,
            pts_count: 1,
            date: 60,
            media: None,
            entities: None,
            ttl_period: None,
        }),
        42,
        "hi",
        None,
        7,
        None,
    );
    assert_eq!(value.pointer("/id"), Some(&json!(12)));
    assert_eq!(value.pointer("/chat"), Some(&Value::Null));
}

/// A reply without the sent message falls back to the call arguments.
#[test]
fn sent_message_json_falls_back_to_the_call_arguments() {
    let value = sent_message_json(&tl::enums::Updates::TooLong, -100123, "v3", None, 7, None);
    assert_eq!(value.pointer("/id"), Some(&json!(0)));
    assert_eq!(value.pointer("/text"), Some(&json!("v3")));
    assert_eq!(value.pointer("/outgoing"), Some(&json!(true)));
    assert_eq!(value.pointer("/chat/id"), Some(&json!(-100123)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("group")));
}

// -- photos ---------------------------------------------------------------

/// A raw TL photo with sizes of mixed kinds, in wire order.
pub(crate) fn tl_photo_media() -> tl::types::MessageMediaPhoto {
    tl::types::MessageMediaPhoto {
        spoiler: false,
        live_photo: false,
        photo: Some(tl::enums::Photo::Photo(tl::types::Photo {
            has_stickers: false,
            id: 5253894098511084693,
            access_hash: -7539493366264245473,
            file_reference: b"reference".to_vec(),
            date: 60,
            sizes: vec![
                // Stripped sizes carry no dimensions and never qualify.
                tl::enums::PhotoSize::PhotoStrippedSize(tl::types::PhotoStrippedSize {
                    r#type: "i".to_string(),
                    bytes: vec![1, 2, 3],
                }),
                // A progressive size counts at its biggest part.
                tl::enums::PhotoSize::Progressive(tl::types::PhotoSizeProgressive {
                    r#type: "f".to_string(),
                    w: 1280,
                    h: 720,
                    sizes: vec![1000, 4200, 7000],
                }),
                tl::enums::PhotoSize::Size(tl::types::PhotoSize {
                    r#type: "m".to_string(),
                    w: 320,
                    h: 180,
                    size: 1200,
                }),
                // The main size: the largest of them all.
                tl::enums::PhotoSize::Size(tl::types::PhotoSize {
                    r#type: "x".to_string(),
                    w: 1280,
                    h: 720,
                    size: 8400,
                }),
            ],
            video_sizes: None,
            dc_id: 2,
        })),
        ttl_seconds: None,
        video: None,
    }
}

/// The largest size gives the photo's dimensions and `file_id`; each
/// smaller plain (not progressive) size becomes a thumbnail.
#[test]
fn photo_media_json_builds_the_pyrogram_photo() {
    let value = photo_media_json(&tl_photo_media()).expect("photo present");
    assert_eq!(value.pointer("/width"), Some(&json!(1280)));
    assert_eq!(value.pointer("/height"), Some(&json!(720)));
    assert_eq!(value.pointer("/file_size"), Some(&json!(8400)));
    assert_eq!(value.pointer("/date"), Some(&json!(60)));

    // Pinned by the golden vectors in file_id.rs.
    assert_eq!(
        value.pointer("/file_id").and_then(Value::as_str),
        Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
    );
    assert_eq!(
        value.pointer("/file_unique_id").and_then(Value::as_str),
        Some("AgADlTxGpdiU6Ug")
    );

    // Only the "m" size becomes a thumbnail (progressive never does,
    // and the largest is not its own thumb), with its own file_id.
    let thumbs = value
        .pointer("/thumbs")
        .and_then(Value::as_array)
        .expect("thumbs");
    assert_eq!(thumbs.len(), 1);
    assert_eq!(thumbs[0].pointer("/width"), Some(&json!(320)));
    assert_eq!(thumbs[0].pointer("/height"), Some(&json!(180)));
    assert_eq!(thumbs[0].pointer("/file_size"), Some(&json!(1200)));
    assert_eq!(
        thumbs[0].pointer("/file_id").and_then(Value::as_str),
        Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA20ABx4E")
    );
    // Pyrogram gives every thumbnail the photo's unique id.
    assert_eq!(
        thumbs[0].pointer("/file_unique_id").and_then(Value::as_str),
        Some("AgADlTxGpdiU6Ug")
    );
}

/// A photo whose only real size is progressive has a main size but no
/// plain sizes, hence no thumbs.
#[test]
fn photo_media_json_handles_progressive_only_photos() {
    let mut media = tl_photo_media();
    let Some(tl::enums::Photo::Photo(photo)) = media.photo.as_mut() else {
        unreachable!()
    };
    photo
        .sizes
        .retain(|size| !matches!(size, tl::enums::PhotoSize::Size(_)));
    let value = photo_media_json(&media).expect("photo present");
    assert_eq!(value.pointer("/file_size"), Some(&json!(7000)));
    assert_eq!(value.pointer("/thumbs"), Some(&Value::Null));
}

/// A photo message keeps the `photo` media kind even when the photo
/// object is empty, as in Pyrogram.
#[test]
fn photo_media_json_handles_empty_photos() {
    let empty = tl::types::MessageMediaPhoto {
        spoiler: false,
        live_photo: false,
        photo: Some(tl::enums::Photo::Empty(tl::types::PhotoEmpty { id: 5 })),
        ttl_seconds: None,
        video: None,
    };
    assert!(photo_media_json(&empty).is_none());

    // Still routed as a photo through `raw_message_json`.
    let mut message = tl_message(
        5,
        "a caption",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Photo(empty));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("photo")));
    assert_eq!(value.pointer("/photo"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
}

// -- polls ----------------------------------------------------------------

/// A raw `messageMediaPoll` with three numbered answers.
fn tl_poll_media(quiz: bool) -> tl::types::MessageMediaPoll {
    let answer = |i: u8, text: &str| {
        tl::enums::PollAnswer::Answer(tl::types::PollAnswer {
            text: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                text: text.to_string(),
                entities: Vec::new(),
            }),
            option: vec![i],
            media: None,
            added_by: None,
            date: None,
        })
    };
    tl::types::MessageMediaPoll {
        poll: tl::enums::Poll::Poll(tl::types::Poll {
            id: 123456789,
            closed: false,
            public_voters: false,
            multiple_choice: !quiz,
            quiz,
            open_answers: false,
            revoting_disabled: false,
            shuffle_answers: false,
            hide_results_until_close: false,
            creator: false,
            subscribers_only: false,
            question: tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
                text: "Is this a poll question?".to_string(),
                entities: Vec::new(),
            }),
            answers: vec![answer(0, "Yes"), answer(1, "Maybe"), answer(2, "No")],
            close_period: Some(300),
            close_date: Some(200),
            countries_iso2: None,
            hash: 0,
        }),
        results: tl::enums::PollResults::Results(Box::new(tl::types::PollResults {
            min: false,
            has_unread_votes: false,
            can_view_stats: false,
            results: None,
            total_voters: Some(0),
            recent_voters: None,
            solution: if quiz { Some("Nope".to_string()) } else { None },
            solution_entities: if quiz {
                Some(vec![tl::enums::MessageEntity::Bold(
                    tl::types::MessageEntityBold {
                        offset: 0,
                        length: 4,
                    },
                )])
            } else {
                None
            },
            solution_media: None,
        })),
        attached_media: None,
    }
}

/// A freshly sent poll: string id, `is_anonymous` from `public_voters`,
/// no votes yet.
#[test]
fn updates_poll_json_reads_vote_results_and_edited_polls() {
    let media = tl_poll_media(false);
    let vote = tl::enums::Update::MessagePoll(tl::types::UpdateMessagePoll {
        peer: None,
        msg_id: None,
        top_msg_id: None,
        poll_id: 123456789,
        poll: Some(media.poll.clone()),
        results: media.results.clone(),
    });
    let updates = tl::enums::Updates::Updates(tl::types::Updates {
        updates: vec![vote],
        users: Vec::new(),
        chats: Vec::new(),
        date: 0,
        seq: 0,
    });
    let poll = updates_poll_json(&updates).expect("a poll");
    assert_eq!(poll.pointer("/id"), Some(&json!("123456789")));

    let mut message = bare_message(5, 42, "", true);
    message.media = Some(tl::enums::MessageMedia::Poll(Box::new(media)));
    let edited = tl::enums::Update::EditMessage(tl::types::UpdateEditMessage {
        message: tl::enums::Message::Message(message),
        pts: 0,
        pts_count: 0,
    });
    let updates = tl::enums::Updates::Updates(tl::types::Updates {
        updates: vec![edited],
        users: Vec::new(),
        chats: Vec::new(),
        date: 0,
        seq: 0,
    });
    assert!(updates_poll_json(&updates).is_some());

    let empty = tl::enums::Updates::TooLong;
    assert!(updates_poll_json(&empty).is_none());
}

#[test]
fn poll_media_json_builds_the_pyrogram_poll() {
    let value = poll_media_json(&tl_poll_media(false), &[], &[]);
    assert_eq!(value.pointer("/id"), Some(&json!("123456789")));
    assert_eq!(
        value.pointer("/question"),
        Some(&json!("Is this a poll question?"))
    );
    assert_eq!(value.pointer("/is_anonymous"), Some(&json!(true)));
    assert_eq!(value.pointer("/type"), Some(&json!("regular")));
    assert_eq!(
        value.pointer("/allows_multiple_answers"),
        Some(&json!(true))
    );
    assert_eq!(value.pointer("/total_voter_count"), Some(&json!(0)));
    assert_eq!(value.pointer("/is_closed"), Some(&json!(false)));
    assert_eq!(value.pointer("/open_period"), Some(&json!(300)));
    assert_eq!(value.pointer("/close_date"), Some(&json!(200)));
    assert_eq!(value.pointer("/chosen_option_id"), Some(&Value::Null));
    assert_eq!(value.pointer("/correct_option_id"), Some(&Value::Null));

    let options = value
        .pointer("/options")
        .and_then(Value::as_array)
        .expect("options");
    assert_eq!(options.len(), 3);
    assert_eq!(options[0].pointer("/text"), Some(&json!("Yes")));
    assert_eq!(options[0].pointer("/voter_count"), Some(&json!(0)));
    // The numbered option bytes, URL-safe base64 without padding.
    assert_eq!(options[0].pointer("/data"), Some(&json!("AA")));
    assert_eq!(options[1].pointer("/data"), Some(&json!("AQ")));
    assert_eq!(options[2].pointer("/data"), Some(&json!("Ag")));

    // A regular poll carries no explanation.
    assert_eq!(value.pointer("/explanation"), Some(&Value::Null));
    assert_eq!(value.pointer("/explanation_entities"), Some(&Value::Null));
}

/// `PollResults` gives per-option counts, the chosen and correct answers
/// as 0-based ids, and the quiz explanation with its entities.
#[test]
fn poll_media_json_reports_votes_and_the_quiz_fields() {
    let mut media = tl_poll_media(true);
    let tl::enums::PollResults::Results(results) = &mut media.results;
    results.results = Some(vec![
        tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
            chosen: false,
            correct: false,
            option: vec![0],
            voters: Some(3),
            recent_voters: None,
        }),
        tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
            chosen: true,
            correct: true,
            option: vec![1],
            voters: Some(2),
            recent_voters: None,
        }),
    ]);
    results.total_voters = Some(5);

    let value = poll_media_json(&media, &[], &[]);
    assert_eq!(value.pointer("/type"), Some(&json!("quiz")));
    assert_eq!(value.pointer("/total_voter_count"), Some(&json!(5)));
    assert_eq!(value.pointer("/chosen_option_id"), Some(&json!(1)));
    assert_eq!(value.pointer("/correct_option_id"), Some(&json!(1)));
    let options = value
        .pointer("/options")
        .and_then(Value::as_array)
        .expect("options");
    assert_eq!(options[0].pointer("/voter_count"), Some(&json!(3)));
    assert_eq!(options[1].pointer("/voter_count"), Some(&json!(2)));
    // An option with no reported result counts zero votes.
    assert_eq!(options[2].pointer("/voter_count"), Some(&json!(0)));

    assert_eq!(value.pointer("/explanation"), Some(&json!("Nope")));
    assert_eq!(
        value.pointer("/explanation_entities/0/type"),
        Some(&json!("bold"))
    );
}

/// Past Pyrogram 2.0.106: several correct options (Pyrogram's field keeps
/// the first), the newer settings, and each option's persistent id.
#[test]
fn poll_media_json_reports_the_fields_past_pyrogram() {
    let mut media = tl_poll_media(true);
    let tl::enums::Poll::Poll(poll) = &mut media.poll;
    poll.revoting_disabled = true;
    poll.subscribers_only = true;
    poll.countries_iso2 = Some(vec!["BR".into()]);
    let tl::enums::PollResults::Results(results) = &mut media.results;
    results.results = Some(
        [true, false, true]
            .iter()
            .enumerate()
            .map(|(i, &correct)| {
                tl::enums::PollAnswerVoters::Voters(tl::types::PollAnswerVoters {
                    chosen: false,
                    correct,
                    option: vec![i as u8],
                    voters: Some(1),
                    recent_voters: None,
                })
            })
            .collect(),
    );
    let value = poll_media_json(&media, &[], &[]);
    assert_eq!(value["correct_option_id"], 2);
    assert_eq!(value["correct_option_ids"], json!([0, 2]));
    assert_eq!(value["allows_revoting"], false);
    assert_eq!(value["members_only"], true);
    assert_eq!(value["country_codes"], json!(["BR"]));
    assert_eq!(value["question_entities"], Value::Null);
    assert_eq!(value["options"][1]["persistent_id"], "AQ");
    assert_eq!(value["options"][1]["added_by_user"], Value::Null);
}

/// Past Pyrogram 2.0.106: media attached to the poll, its quiz explanation
/// and its options, as `PollMedia`.
#[test]
fn poll_media_json_reports_poll_media() {
    let mut media = tl_poll_media(true);
    media.attached_media = Some(tl::enums::MessageMedia::Photo(tl_photo_media()));
    let tl::enums::PollResults::Results(results) = &mut media.results;
    results.solution_media = Some(tl_document(vec![video_attribute()]));
    let tl::enums::Poll::Poll(poll) = &mut media.poll;
    if let tl::enums::PollAnswer::Answer(answer) = &mut poll.answers[0] {
        answer.media = Some(tl::enums::MessageMedia::Geo(tl::types::MessageMediaGeo {
            geo: tl::enums::GeoPoint::Point(tl::types::GeoPoint {
                long: 2.5,
                lat: 1.5,
                access_hash: 0,
                accuracy_radius: None,
            }),
        }));
    }
    if let tl::enums::PollAnswer::Answer(answer) = &mut poll.answers[1] {
        answer.media = Some(tl::enums::MessageMedia::WebPage(
            tl::types::MessageMediaWebPage {
                force_large_media: false,
                force_small_media: false,
                manual: false,
                safe: false,
                webpage: tl::enums::WebPage::Empty(tl::types::WebPageEmpty {
                    id: 1,
                    url: Some("https://example.com".into()),
                }),
            },
        ));
    }
    let value = poll_media_json(&media, &[], &[]);
    let media = value["media"].as_object().unwrap();
    assert_eq!(media.keys().collect::<Vec<_>>(), ["photo"]);
    assert!(media["photo"]["file_id"].is_string());
    assert!(value["explanation_media"]["video"]["file_id"].is_string());
    assert_eq!(value["options"][0]["media"]["location"]["latitude"], 1.5);
    assert_eq!(
        value["options"][1]["media"],
        json!({"link": {"url": "https://example.com"}})
    );
    assert_eq!(value["options"][2]["media"], Value::Null);
}

/// A poll message: kind `poll`, object in `poll`, no caption.
#[test]
fn raw_message_json_routes_poll_media() {
    let mut message = tl_message(
        5,
        "",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Poll(Box::new(tl_poll_media(
        false,
    ))));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("poll")));
    assert_eq!(
        value.pointer("/poll/question"),
        Some(&json!("Is this a poll question?"))
    );
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&Value::Null));
    // The per-kind nulls keep the message field set uniform.
    assert_eq!(value.pointer("/photo"), Some(&Value::Null));
}

// -- documents ------------------------------------------------------------

/// A raw TL document with the given attributes.
pub(crate) fn tl_document(
    attributes: Vec<tl::enums::DocumentAttribute>,
) -> tl::enums::MessageMedia {
    tl::enums::MessageMedia::Document(tl::types::MessageMediaDocument {
        nopremium: false,
        spoiler: false,
        video: false,
        round: false,
        voice: false,
        document: Some(tl::enums::Document::Document(tl::types::Document {
            id: 5253894098511084693,
            access_hash: -7539493366264245473,
            file_reference: b"reference".to_vec(),
            date: 60,
            mime_type: "video/mp4".to_string(),
            size: 4200,
            thumbs: None,
            video_thumbs: None,
            dc_id: 2,
            attributes,
        })),
        alt_documents: None,
        video_cover: None,
        video_timestamp: None,
        ttl_seconds: None,
    })
}

pub(crate) fn video_attribute() -> tl::enums::DocumentAttribute {
    tl::enums::DocumentAttribute::Video(tl::types::DocumentAttributeVideo {
        round_message: false,
        supports_streaming: true,
        nosound: false,
        duration: 61.0,
        w: 1280,
        h: 720,
        preload_prefix_size: None,
        video_start_ts: None,
        video_codec: None,
    })
}

/// Videos classify by their Video attribute (round video becomes a
/// VideoNote) and get a VIDEO file_id.
#[test]
fn document_media_json_classifies_videos() {
    let media = tl_document(vec![
        video_attribute(),
        tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
            file_name: "clip.mp4".to_string(),
        }),
    ]);
    let mut message = tl_message(
        5,
        "a clip",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);

    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("video")));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("a clip")));
    assert_eq!(value.pointer("/video/duration"), Some(&json!(61)));
    assert_eq!(value.pointer("/video/width"), Some(&json!(1280)));
    assert_eq!(value.pointer("/video/height"), Some(&json!(720)));
    assert_eq!(
        value.pointer("/video/supports_streaming"),
        Some(&json!(true))
    );
    assert_eq!(value.pointer("/video/file_name"), Some(&json!("clip.mp4")));
    assert_eq!(value.pointer("/video/file_size"), Some(&json!(4200)));
    // Verified against Pyrogram 2.0.106's `FileId.encode`.
    assert_eq!(
        value.pointer("/video/file_id").and_then(Value::as_str),
        Some("BAACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpceBA")
    );
    // Round video is a VideoNote (`length` is the square side).
    let round = tl::types::DocumentAttributeVideo {
        round_message: true,
        ..match video_attribute() {
            tl::enums::DocumentAttribute::Video(v) => v.clone(),
            _ => unreachable!(),
        }
    };
    let media = tl_document(vec![tl::enums::DocumentAttribute::Video(round)]);
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("video_note")));
    assert_eq!(value.pointer("/video_note/length"), Some(&json!(1280)));
}

/// An `Animated` attribute wins over the Video one: the object is an
/// Animation with the video's dimensions.
#[test]
fn document_media_json_classifies_animations() {
    let media = tl_document(vec![
        video_attribute(),
        tl::enums::DocumentAttribute::Animated,
    ]);
    let mut message = tl_message(
        5,
        "a gif",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);

    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("animation")));
    assert_eq!(value.pointer("/animation/duration"), Some(&json!(61)));
    assert_eq!(value.pointer("/animation/width"), Some(&json!(1280)));
    assert_eq!(value.pointer("/video"), Some(&Value::Null));
}

/// Video stickers carry no ImageSize attribute: their size comes from
/// the Video attribute, and an empty `alt` is no emoji.
#[test]
fn document_media_json_sizes_video_stickers() {
    let media = tl_document(vec![
        video_attribute(),
        tl::enums::DocumentAttribute::Sticker(tl::types::DocumentAttributeSticker {
            mask: false,
            alt: String::new(),
            stickerset: tl::enums::InputStickerSet::Empty,
            mask_coords: None,
        }),
    ]);
    let tl::enums::MessageMedia::Document(document) = &media else {
        unreachable!()
    };
    let (kind, value) = document_media_json(document).expect("a document");
    assert_eq!(kind, "sticker");
    assert_eq!(value.pointer("/width"), Some(&json!(1280)));
    assert_eq!(value.pointer("/emoji"), Some(&Value::Null));

    let plain = tl_document(vec![tl::enums::DocumentAttribute::Sticker(
        tl::types::DocumentAttributeSticker {
            mask: false,
            alt: "🙂".into(),
            stickerset: tl::enums::InputStickerSet::Empty,
            mask_coords: None,
        },
    )]);
    let tl::enums::MessageMedia::Document(document) = &plain else {
        unreachable!()
    };
    let (_, value) = document_media_json(document).expect("a document");
    assert_eq!(value.pointer("/width"), Some(&json!(512)));
    assert_eq!(value.pointer("/emoji"), Some(&json!("🙂")));
}

/// The Audio attribute's `voice` flag splits voice notes from audio.
#[test]
fn document_media_json_classifies_audio_and_voice() {
    let audio = tl_document(vec![
        tl::enums::DocumentAttribute::Audio(tl::types::DocumentAttributeAudio {
            voice: false,
            duration: 213,
            title: Some("Track".to_string()),
            performer: Some("Artist".to_string()),
            waveform: None,
        }),
        tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
            file_name: "track.mp3".to_string(),
        }),
    ]);
    let mut message = tl_message(
        5,
        "listen",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(audio);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("audio")));
    assert_eq!(value.pointer("/audio/duration"), Some(&json!(213)));
    assert_eq!(value.pointer("/audio/title"), Some(&json!("Track")));
    assert_eq!(value.pointer("/audio/performer"), Some(&json!("Artist")));
    assert_eq!(value.pointer("/audio/file_name"), Some(&json!("track.mp3")));

    let voice = tl_document(vec![tl::enums::DocumentAttribute::Audio(
        tl::types::DocumentAttributeAudio {
            voice: true,
            duration: 7,
            title: None,
            performer: None,
            waveform: Some(vec![1, 2, 3, 4]),
        },
    )]);
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(voice);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("voice")));
    assert_eq!(value.pointer("/voice/duration"), Some(&json!(7)));
    // voice notes carry no filename attribute in Pyrogram's type
    assert_eq!(value.pointer("/voice/file_name"), Some(&Value::Null));
    assert_eq!(
        value.pointer("/voice/waveform").and_then(Value::as_str),
        Some("AQIDBA")
    );
}

/// A document with no recognized attribute is a plain Document; media
/// Pyrogram has no type for counts as none.
#[test]
fn document_media_json_classifies_plain_documents() {
    let media = tl_document(vec![tl::enums::DocumentAttribute::Filename(
        tl::types::DocumentAttributeFilename {
            file_name: "report.pdf".to_string(),
        },
    )]);
    let mut message = tl_message(
        5,
        "here",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);

    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("document")));
    assert_eq!(
        value.pointer("/document/file_name"),
        Some(&json!("report.pdf"))
    );
    assert_eq!(
        value.pointer("/document/mime_type"),
        Some(&json!("video/mp4"))
    );

    // Unknown media: no media.
    let mut message = tl_message(
        5,
        "a thing",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Unsupported);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!(false)));
    assert_eq!(value.pointer("/text"), Some(&json!("a thing")));
    assert_eq!(value.pointer("/document"), Some(&Value::Null));
}

/// The message's entity list maps onto Pyrogram's `MessageEntityType`
/// values, extras included (url, language).
#[test]
fn entities_value_maps_the_types() {
    let entities = vec![
        tl::enums::MessageEntity::Bold(tl::types::MessageEntityBold {
            offset: 0,
            length: 4,
        }),
        tl::enums::MessageEntity::Pre(tl::types::MessageEntityPre {
            offset: 5,
            length: 3,
            language: "python".to_string(),
        }),
        tl::enums::MessageEntity::TextUrl(tl::types::MessageEntityTextUrl {
            offset: 9,
            length: 4,
            url: "https://example.com".to_string(),
        }),
    ];
    let value = entities_value(Some(&entities));
    let list = value.as_array().expect("entities");
    assert_eq!(list[0].pointer("/type"), Some(&json!("bold")));
    assert_eq!(list[1].pointer("/language"), Some(&json!("python")));
    assert_eq!(list[2].pointer("/url"), Some(&json!("https://example.com")));
    // no entities at all -> null (the schema's None)
    assert_eq!(entities_value(None), Value::Null);
}

/// A photo send echo: the text is the caption and `photo` is filled.
#[test]
fn raw_message_json_parses_photo_media() {
    let mut message = tl_message(
        5,
        "a caption",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Photo(tl_photo_media()));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("photo")));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
    assert_eq!(value.pointer("/photo/width"), Some(&json!(1280)));
    assert_eq!(
        value.pointer("/photo/file_id").and_then(Value::as_str),
        Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
    );
}

/// The short echo of a private photo send carries the photo.
#[test]
fn short_sent_message_json_parses_photo_media() {
    let short = tl::types::UpdateShortSentMessage {
        out: true,
        id: 12,
        pts: 1,
        pts_count: 1,
        date: 60,
        media: Some(tl::enums::MessageMedia::Photo(tl_photo_media())),
        entities: None,
        ttl_period: None,
    };
    let value = short_sent_message_json(&short, 42, "a caption", Some(3));
    assert_eq!(value.pointer("/media"), Some(&json!("photo")));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("a caption")));
    assert_eq!(value.pointer("/photo/file_size"), Some(&json!(8400)));
}

/// The no-echo fallback of a photo send keeps the media kind and caption.
#[test]
fn sent_message_json_photo_fallback_keeps_the_return_contract() {
    let value = sent_message_json(
        &tl::enums::Updates::TooLong,
        42,
        "v3",
        None,
        7,
        Some(MEDIA_KIND_PHOTO),
    );
    assert_eq!(value.pointer("/id"), Some(&json!(0)));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("v3")));
    assert_eq!(value.pointer("/media"), Some(&json!("photo")));
    assert_eq!(value.pointer("/photo"), Some(&Value::Null));
}

/// Location (an empty point keeps the kind but no object), venue,
/// contact and dice messages; the text becomes the caption.
#[test]
fn geo_contact_dice_media_route_like_pyrogram() {
    let point = tl::enums::GeoPoint::Point(tl::types::GeoPoint {
        long: -46.65,
        lat: -23.55,
        access_hash: 0,
        accuracy_radius: None,
    });
    let mut message = tl_message(
        5,
        "meet me there",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );

    let media = tl::enums::MessageMedia::Geo(tl::types::MessageMediaGeo { geo: point.clone() });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("location")));
    assert_eq!(value.pointer("/text"), Some(&Value::Null));
    assert_eq!(value.pointer("/caption"), Some(&json!("meet me there")));
    assert_eq!(value.pointer("/location/longitude"), Some(&json!(-46.65)));
    assert_eq!(value.pointer("/location/latitude"), Some(&json!(-23.55)));

    // An empty point: still location media, no typed object.
    let media = tl::enums::MessageMedia::Geo(tl::types::MessageMediaGeo {
        geo: tl::enums::GeoPoint::Empty,
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("location")));
    assert_eq!(value.pointer("/location"), Some(&Value::Null));

    let media = tl::enums::MessageMedia::Venue(tl::types::MessageMediaVenue {
        geo: point,
        title: "Parks".to_string(),
        address: "Downtown".to_string(),
        provider: "foursquare".to_string(),
        venue_id: "4bf58dd8d48988d1e094173d".to_string(),
        venue_type: "arts_entertainment/default".to_string(),
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("venue")));
    assert_eq!(value.pointer("/venue/title"), Some(&json!("Parks")));
    assert_eq!(value.pointer("/venue/address"), Some(&json!("Downtown")));
    assert_eq!(
        value
            .pointer("/venue/foursquare_id")
            .and_then(Value::as_str),
        Some("4bf58dd8d48988d1e094173d")
    );
    assert_eq!(
        value.pointer("/venue/foursquare_type"),
        Some(&json!("arts_entertainment/default"))
    );
    assert_eq!(
        value.pointer("/venue/location/latitude"),
        Some(&json!(-23.55))
    );

    // An empty foursquare id collapses to null, the type rides verbatim.
    let media = tl::enums::MessageMedia::Venue(tl::types::MessageMediaVenue {
        geo: tl::enums::GeoPoint::Empty,
        title: "Somewhere".to_string(),
        address: "Nowhere".to_string(),
        provider: "foursquare".to_string(),
        venue_id: String::new(),
        venue_type: String::new(),
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/venue/foursquare_id"), Some(&Value::Null));
    assert_eq!(value.pointer("/venue/foursquare_type"), Some(&json!("")));

    let media = tl::enums::MessageMedia::Contact(tl::types::MessageMediaContact {
        phone_number: "+1-123-456-7890".to_string(),
        first_name: "Name".to_string(),
        last_name: String::new(),
        vcard: String::new(),
        user_id: 42,
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("contact")));
    assert_eq!(
        value.pointer("/contact/phone_number"),
        Some(&json!("+1-123-456-7890"))
    );
    assert_eq!(value.pointer("/contact/first_name"), Some(&json!("Name")));
    assert_eq!(value.pointer("/contact/last_name"), Some(&Value::Null));
    assert_eq!(value.pointer("/contact/vcard"), Some(&Value::Null));
    assert_eq!(value.pointer("/contact/user_id"), Some(&json!(42)));

    // The zero user id of an unregistered contact collapses to null.
    let media = tl::enums::MessageMedia::Contact(tl::types::MessageMediaContact {
        phone_number: "+1-123-456-7890".to_string(),
        first_name: "Name".to_string(),
        last_name: "McName".to_string(),
        vcard: "BEGIN:VCARD\nEND:VCARD".to_string(),
        user_id: 0,
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/contact/user_id"), Some(&Value::Null));
    assert_eq!(value.pointer("/contact/last_name"), Some(&json!("McName")));

    let media = tl::enums::MessageMedia::Dice(tl::types::MessageMediaDice {
        value: 4,
        emoticon: "🎲".to_string(),
        game_outcome: None,
    });
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(media);
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("dice")));
    assert_eq!(value.pointer("/dice/emoji"), Some(&json!("🎲")));
    assert_eq!(value.pointer("/dice/value"), Some(&json!(4)));
    // the per-kind nulls keep the message field set uniform
    assert_eq!(value.pointer("/location"), Some(&Value::Null));
}

/// A game message: identity and texts, the cover `photo`, and the
/// optional `animation`.
#[test]
fn game_media_json_builds_the_pyrogram_game() {
    let photo = match tl_photo_media().photo {
        Some(tl::enums::Photo::Photo(p)) => p,
        _ => unreachable!("the test photo carries one"),
    };
    let document = tl::types::Document {
        id: 5253894098511084693,
        access_hash: -7539493366264245473,
        file_reference: b"reference".to_vec(),
        date: 60,
        mime_type: "video/mp4".to_string(),
        size: 4200,
        thumbs: None,
        video_thumbs: None,
        dc_id: 2,
        attributes: vec![
            video_attribute(),
            tl::enums::DocumentAttribute::Filename(tl::types::DocumentAttributeFilename {
                file_name: "game.mp4".to_string(),
            }),
        ],
    };
    let media = tl::types::MessageMediaGame {
        game: tl::enums::Game::Game(tl::types::Game {
            id: 77,
            access_hash: 78,
            short_name: "mygame".to_string(),
            title: "The Game".to_string(),
            description: "play it".to_string(),
            photo: tl::enums::Photo::Photo(photo),
            document: Some(tl::enums::Document::Document(document)),
        }),
    };

    let mut message = tl_message(
        5,
        "",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        true,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Game(media));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/media"), Some(&json!("game")));
    assert_eq!(value.pointer("/game/id"), Some(&json!(77)));
    assert_eq!(value.pointer("/game/title"), Some(&json!("The Game")));
    assert_eq!(value.pointer("/game/short_name"), Some(&json!("mygame")));
    assert_eq!(value.pointer("/game/description"), Some(&json!("play it")));
    // The cover photo packs like a message photo.
    assert_eq!(
        value.pointer("/game/photo/file_id").and_then(Value::as_str),
        Some("AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E")
    );
    assert_eq!(value.pointer("/game/photo/width"), Some(&json!(1280)));
    // the game's MP4: an Animation with the video attribute's dimensions
    assert_eq!(value.pointer("/game/animation/duration"), Some(&json!(61)));
    assert_eq!(value.pointer("/game/animation/width"), Some(&json!(1280)));
    assert_eq!(value.pointer("/game/animation/height"), Some(&json!(720)));
    assert_eq!(
        value.pointer("/game/animation/file_name"),
        Some(&json!("game.mp4"))
    );
    assert_eq!(
        value
            .pointer("/game/animation/file_id")
            .and_then(Value::as_str),
        Some("CgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpceBA")
    );

    // A game without the animation document keeps it null.
    let media = tl::types::MessageMediaGame {
        game: tl::enums::Game::Game(tl::types::Game {
            id: 77,
            access_hash: 78,
            short_name: "mygame".to_string(),
            title: "The Game".to_string(),
            description: "play it".to_string(),
            photo: tl::enums::Photo::Empty(tl::types::PhotoEmpty { id: 5 }),
            document: None,
        }),
    };
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.media = Some(tl::enums::MessageMedia::Game(media));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/game/photo"), Some(&Value::Null));
    assert_eq!(value.pointer("/game/animation"), Some(&Value::Null));
}

fn tl_dialog(peer: tl::enums::Peer, unread: i32) -> tl::types::Dialog {
    tl::types::Dialog {
        spam: false,
        pinned: false,
        unread_mark: true,
        view_forum_as_messages: false,
        peer,
        top_message: 0,
        read_inbox_max_id: 0,
        read_outbox_max_id: 0,
        unread_count: unread,
        unread_mentions_count: 2,
        unread_reactions_count: 0,
        unread_poll_votes_count: 0,
        notify_settings: tl::enums::PeerNotifySettings::Settings(tl::types::PeerNotifySettings {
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
        }),
        pts: None,
        draft: None,
        folder_id: None,
        ttl_period: None,
    }
}

/// A dialog pairs its typed chat with its top message, matched by peer
/// (`messageEmpty` skipped), plus the dialog's own counters.
#[test]
fn dialog_json_pairs_the_top_message_by_peer() {
    let peer = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 });
    let value = dialog_json(
        &tl_dialog(peer, 12),
        &[
            tl_message(
                9,
                "top of a private chat",
                tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                None,
                false,
            ),
            tl::enums::Message::Empty(tl::types::MessageEmpty {
                peer_id: None,
                id: 8,
            }),
            tl_message(
                5,
                "top of the channel",
                tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 7 }),
                None,
                true,
            ),
        ],
        &[raw_user(None)],
        &[tl_channel(7, "Team", true)],
    );
    assert_eq!(value.pointer("/chat/id"), Some(&json!(-1000000000007i64)));
    assert_eq!(value.pointer("/chat/type"), Some(&json!("supergroup")));
    assert_eq!(value.pointer("/top_message/id"), Some(&json!(5)));
    assert_eq!(
        value.pointer("/top_message/text"),
        Some(&json!("top of the channel"))
    );
    assert_eq!(value.pointer("/unread_messages_count"), Some(&json!(12)));
    assert_eq!(value.pointer("/unread_mentions_count"), Some(&json!(2)));
    assert_eq!(value.pointer("/unread_mark"), Some(&json!(true)));
    assert_eq!(value.pointer("/is_pinned"), Some(&json!(false)));
}

/// A dialog whose top message the reply lacks (or has only as
/// `messageEmpty`) gets a `null` top message.
#[test]
fn dialog_json_top_message_is_null_when_the_envelope_lacks_it() {
    let peer = tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 });
    let with_empty = dialog_json(
        &tl_dialog(peer.clone(), 1),
        &[tl::enums::Message::Empty(tl::types::MessageEmpty {
            peer_id: None,
            id: 8,
        })],
        &[raw_user(None)],
        &[],
    );
    assert_eq!(with_empty.pointer("/top_message"), Some(&Value::Null));
    assert_eq!(with_empty.pointer("/chat/type"), Some(&json!("private")));

    let with_none = dialog_json(&tl_dialog(peer, 1), &[], &[raw_user(None)], &[]);
    assert_eq!(with_none.pointer("/top_message"), Some(&Value::Null));
}

fn banned_rights(denied: &[&str]) -> tl::enums::ChatBannedRights {
    let d = |name: &str| denied.contains(&name);
    tl::enums::ChatBannedRights::Rights(tl::types::ChatBannedRights {
        view_messages: false,
        send_messages: d("send_messages"),
        send_media: false,
        send_stickers: d("send_stickers"),
        send_gifs: d("send_gifs"),
        send_games: d("send_games"),
        send_inline: d("send_inline"),
        embed_links: false,
        send_polls: false,
        change_info: false,
        invite_users: false,
        pin_messages: false,
        manage_topics: false,
        send_photos: false,
        send_videos: false,
        send_roundvideos: false,
        send_audios: false,
        send_voices: false,
        send_docs: false,
        send_plain: false,
        edit_rank: d("edit_rank"),
        send_reactions: d("send_reactions"),
        manage_linked_peers: false,
        until_date: 0,
    })
}

/// `can_send_other_messages` is allowed while any of the four "other"
/// kinds is, like Pyrogram's `ChatPermissions._parse`.
#[test]
fn banned_rights_json_follows_pyrogram_permissions() {
    let other = |denied: &[&str]| {
        banned_rights_json(&banned_rights(denied))["can_send_other_messages"].clone()
    };
    assert_eq!(other(&[]), json!(true));
    assert_eq!(other(&["send_stickers"]), json!(true));
    assert_eq!(
        other(&["send_stickers", "send_gifs", "send_games", "send_inline"]),
        json!(false)
    );
    let value = banned_rights_json(&banned_rights(&["send_messages"]));
    assert_eq!(value["can_send_messages"], json!(false));
    assert_eq!(value["can_send_polls"], json!(true));
    assert_eq!(value["can_react_to_messages"], json!(true));
    let value = banned_rights_json(&banned_rights(&["send_reactions", "edit_rank"]));
    assert_eq!(value["can_react_to_messages"], json!(false));
    assert_eq!(value["can_edit_tag"], json!(false));
}

#[test]
fn admin_rights_json_maps_other_to_can_manage_chat() {
    let rights = tl::enums::ChatAdminRights::Rights(tl::types::ChatAdminRights {
        change_info: false,
        post_messages: false,
        edit_messages: false,
        delete_messages: true,
        ban_users: false,
        invite_users: false,
        pin_messages: false,
        add_admins: false,
        anonymous: false,
        manage_call: false,
        other: true,
        manage_topics: false,
        post_stories: false,
        edit_stories: false,
        delete_stories: false,
        manage_direct_messages: false,
        manage_ranks: true,
        manage_linked_peers: false,
        manage_welcome_messages: false,
    });
    let value = admin_rights_json(&rights);
    assert_eq!(value["can_manage_tags"], json!(true));
    assert_eq!(value["can_manage_direct_messages"], json!(false));
    assert_eq!(value["can_manage_chat"], json!(true));
    assert_eq!(value["can_delete_messages"], json!(true));
    assert_eq!(value["can_change_info"], json!(false));
}

/// Inline message ids use the Bot API's packed string form.
#[test]
fn pack_inline_message_id_matches_the_bot_api_format() {
    let id = tl::enums::InputBotInlineMessageId::Id(tl::types::InputBotInlineMessageId {
        dc_id: 2,
        id: 123456789,
        access_hash: -42,
    });
    assert_eq!(pack_inline_message_id(&id), "AgAAABXNWwcAAAAA1v________8");
    let id64 = tl::enums::InputBotInlineMessageId::Id64(tl::types::InputBotInlineMessageId64 {
        dc_id: 4,
        owner_id: 777,
        id: 55,
        access_hash: -9,
    });
    assert_eq!(
        pack_inline_message_id(&id64),
        "BAAAAAkDAAAAAAAANwAAAPf_________"
    );
    for packed in [
        "AgAAABXNWwcAAAAA1v________8",
        "BAAAAAkDAAAAAAAANwAAAPf_________",
    ] {
        let unpacked = unpack_inline_message_id(packed).expect("a packed id");
        assert_eq!(pack_inline_message_id(&unpacked), packed);
    }
    assert!(unpack_inline_message_id("AgAAAA").is_none());
    assert!(unpack_inline_message_id("not base64!").is_none());
}

/// Forward, via-bot and grouping fields; users from the reply when
/// present, stubs by id otherwise.
#[test]
fn raw_message_json_carries_forward_and_via_fields() {
    let mut message = tl_message(
        5,
        "fwd",
        tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
        None,
        false,
    );
    let tl::enums::Message::Message(m) = &mut message else {
        unreachable!()
    };
    m.via_bot_id = Some(77);
    m.grouped_id = Some(123);
    m.fwd_from = Some(tl::enums::MessageFwdHeader::Header(
        tl::types::MessageFwdHeader {
            imported: false,
            saved_out: false,
            from_id: Some(tl::enums::Peer::Channel(tl::types::PeerChannel {
                channel_id: 9,
            })),
            from_name: None,
            date: 50,
            channel_post: Some(11),
            post_author: Some("ed".into()),
            saved_from_peer: None,
            saved_from_msg_id: None,
            saved_from_id: None,
            saved_from_name: None,
            saved_date: None,
            psa_type: None,
        },
    ));
    let value = raw_message_json(&message, &[], &[]);
    assert_eq!(value.pointer("/via_bot/id"), Some(&json!(77)));
    assert_eq!(value.pointer("/media_group_id"), Some(&json!("123")));
    assert_eq!(value.pointer("/forward_date"), Some(&json!(50)));
    assert_eq!(
        value.pointer("/forward_from_chat/type"),
        Some(&json!("channel"))
    );
    assert_eq!(value.pointer("/forward_from_message_id"), Some(&json!(11)));
    assert_eq!(value.pointer("/forward_signature"), Some(&json!("ed")));
    assert_eq!(value.pointer("/service"), Some(&Value::Null));
}

/// Chats carry the Bot API's colors, emoji status and active usernames
/// (past Pyrogram 2.0.106); without a color the accent is the id's default.
#[test]
fn raw_chats_carry_colors_emoji_status_and_usernames() {
    let tl::enums::Chat::Channel(mut channel) = tl_channel(10, "News", false) else {
        unreachable!("tl_channel builds a channel")
    };
    let plain = raw_chat_json(&tl::enums::Chat::Channel(channel.clone()));
    assert_eq!(plain["accent_color_id"], 3);
    assert!(plain["background_custom_emoji_id"].is_null());
    assert!(plain["profile_accent_color_id"].is_null());
    assert!(plain["emoji_status_custom_emoji_id"].is_null());
    assert!(plain["active_usernames"].is_null());
    assert!(plain["unique_gift_colors"].is_null());

    channel.color = Some(tl::enums::PeerColor::Color(tl::types::PeerColor {
        color: Some(5),
        background_emoji_id: Some(99),
    }));
    channel.profile_color = Some(tl::enums::PeerColor::Color(tl::types::PeerColor {
        color: Some(2),
        background_emoji_id: None,
    }));
    channel.emoji_status = Some(tl::enums::EmojiStatus::Status(tl::types::EmojiStatus {
        document_id: 77,
        until: Some(1000),
    }));
    channel.usernames = Some(vec![
        tl::enums::Username::Username(tl::types::Username {
            editable: true,
            active: true,
            deletable: false,
            expired: false,
            username: "news".into(),
        }),
        tl::enums::Username::Username(tl::types::Username {
            editable: false,
            active: false,
            deletable: false,
            expired: false,
            username: "old".into(),
        }),
    ]);
    let value = raw_chat_json(&tl::enums::Chat::Channel(channel.clone()));
    assert_eq!(value["accent_color_id"], 5);
    assert_eq!(value["background_custom_emoji_id"], "99");
    assert_eq!(value["profile_accent_color_id"], 2);
    assert!(value["profile_background_custom_emoji_id"].is_null());
    assert_eq!(value["emoji_status_custom_emoji_id"], "77");
    assert_eq!(value["emoji_status_expiration_date"], 1000);
    assert_eq!(value["active_usernames"], json!(["news"]));

    channel.color = Some(tl::enums::PeerColor::Collectible(
        tl::types::PeerColorCollectible {
            collectible_id: 1,
            gift_emoji_id: 11,
            background_emoji_id: 12,
            accent_color: 0xff0000,
            colors: vec![1],
            dark_accent_color: None,
            dark_colors: None,
        },
    ));
    let value = raw_chat_json(&tl::enums::Chat::Channel(channel));
    assert_eq!(value["accent_color_id"], 3);
    assert_eq!(value["background_custom_emoji_id"], "12");
    assert_eq!(value["unique_gift_colors"]["model_custom_emoji_id"], "11");

    let user = raw_user_chat_json(&raw_user(None));
    assert_eq!(user["accent_color_id"], 0);
    assert_eq!(user["active_usernames"], json!(["alice"]));
    assert_eq!(raw_chat_json(&tl_group(9, "Pals"))["accent_color_id"], 2);
}

/// Bots carry what they can do; users leave it null. Both carry their
/// usernames and colors (past Pyrogram 2.0.106).
#[test]
fn raw_users_carry_bot_capabilities_and_colors() {
    let value = raw_user_json(&raw_user(None));
    assert!(value["can_join_groups"].is_null());
    assert!(value["supports_inline_queries"].is_null());
    assert!(value["added_to_attachment_menu"].is_null());
    assert!(value["has_topic_sidebar"].is_null());
    assert_eq!(value["active_usernames"], json!(["alice"]));
    assert_eq!(value["accent_color_id"], 0);

    let mut bot = raw_user(None);
    let tl::enums::User::User(u) = &mut bot else {
        unreachable!()
    };
    u.bot = true;
    u.bot_chat_history = true;
    u.bot_inline_placeholder = Some(String::new());
    u.bot_business = true;
    u.bot_guard = true;
    u.color = Some(tl::enums::PeerColor::Color(tl::types::PeerColor {
        color: Some(6),
        background_emoji_id: Some(5),
    }));
    let value = raw_user_json(&bot);
    assert_eq!(value["can_join_groups"], true);
    assert_eq!(value["can_read_all_group_messages"], true);
    assert_eq!(value["supports_inline_queries"], true);
    assert_eq!(value["can_connect_to_business"], true);
    assert_eq!(value["supports_join_request_queries"], true);
    assert_eq!(value["has_main_web_app"], false);
    assert_eq!(value["can_manage_bots"], false);
    // the default placeholder is no placeholder
    assert!(value["inline_query_placeholder"].is_null());
    assert_eq!(value["needs_inline_query_location"], false);
    assert_eq!(value["has_topic_sidebar"], false);
    assert_eq!(value["accent_color_id"], 6);
    assert_eq!(value["background_custom_emoji_id"], "5");

    let tl::enums::User::User(u) = &mut bot else {
        unreachable!()
    };
    u.bot_inline_placeholder = Some("Search…".into());
    u.bot_inline_geo = true;
    u.bot_forum_sidebar = true;
    let value = raw_user_json(&bot);
    assert_eq!(value["inline_query_placeholder"], "Search…");
    assert_eq!(value["needs_inline_query_location"], true);
    assert_eq!(value["has_topic_sidebar"], true);
}

/// Members carry their tag, and subscribers when their subscription ends
/// (past Pyrogram 2.0.106).
#[test]
fn channel_members_carry_their_tag_and_subscription() {
    let member = tl::enums::ChannelParticipant::Participant(tl::types::ChannelParticipant {
        user_id: 42,
        date: 10,
        subscription_until_date: Some(2000),
        rank: Some("vip".into()),
    });
    let value = channel_member_json(&member, &[raw_user(None)], &[]);
    assert_eq!(value["tag"], "vip");
    assert_eq!(value["subscription_until_date"], 2000);
    assert!(value["until_date"].is_null());
}

/// Without `from_id`, the sender comes from the chat as in Pyrogram: the
/// other user of an incoming private message, the account itself for an
/// outgoing one, the channel for a channel post.
#[test]
fn raw_messages_without_from_id_take_the_sender_from_the_chat() {
    let incoming = raw_message_json(
        &tl::enums::Message::Message(bare_message(4, 42, "hi", false)),
        &[raw_user(None)],
        &[],
    );
    assert_eq!(incoming.pointer("/from_user/id"), Some(&json!(42)));
    assert_eq!(incoming.pointer("/sender_chat"), Some(&Value::Null));

    let mut me = raw_user(None);
    if let tl::enums::User::User(u) = &mut me {
        u.id = 7;
        u.is_self = true;
    }
    let outgoing = raw_message_json(
        &tl::enums::Message::Message(bare_message(5, 42, "hey", true)),
        &[raw_user(None), me],
        &[],
    );
    assert_eq!(outgoing.pointer("/from_user/id"), Some(&json!(7)));

    let mut post = bare_message(6, -1000000000007, "news", false);
    post.post = true;
    let post = raw_message_json(
        &tl::enums::Message::Message(post),
        &[],
        &[tl_channel(7, "News", false)],
    );
    assert_eq!(post.pointer("/from_user"), Some(&Value::Null));
    assert_eq!(
        post.pointer("/sender_chat/id"),
        Some(&json!(-1000000000007_i64))
    );
    assert_eq!(post.pointer("/sender_chat/type"), Some(&json!("channel")));

    // a supergroup message without a sender (a send echo) stays unattributed
    let group = raw_message_json(
        &tl::enums::Message::Message(bare_message(7, -1000000000008, "hi", true)),
        &[],
        &[tl_channel(8, "Pals", true)],
    );
    assert_eq!(group.pointer("/sender_chat"), Some(&Value::Null));
}

fn tl_service(action: tl::enums::MessageAction) -> tl::enums::Message {
    tl::enums::Message::Service(tl::types::MessageService {
        out: false,
        mentioned: false,
        media_unread: false,
        reactions_are_possible: false,
        silent: false,
        post: false,
        legacy: false,
        id: 9,
        from_id: Some(tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 })),
        peer_id: tl::enums::Peer::Chat(tl::types::PeerChat { chat_id: 7 }),
        saved_peer_id: None,
        reply_to: None,
        date: 60,
        action,
        reactions: None,
        ttl_period: None,
    })
}

/// An approved join request lists the new member, and is marked so shim
/// clients (Pyrogram 2.0.106 had no kind for it) can drop it.
#[test]
fn joins_by_request_are_marked() {
    let joined = raw_message_json(
        &tl_service(tl::enums::MessageAction::ChatJoinedByRequest),
        &[raw_user(None)],
        &[tl_group(7, "Pals")],
    );
    assert_eq!(joined["service"], "new_chat_members");
    assert_eq!(joined.pointer("/new_chat_members/0/id"), Some(&json!(42)));
    assert_eq!(joined["joined_by_request"], true);

    let by_link = raw_message_json(
        &tl_service(tl::enums::MessageAction::ChatJoinedByLink(
            tl::types::MessageActionChatJoinedByLink { inviter_id: 5 },
        )),
        &[raw_user(None)],
        &[tl_group(7, "Pals")],
    );
    assert_eq!(by_link["service"], "new_chat_members");
    assert!(by_link.get("joined_by_request").is_none());
}

/// Service messages, of any kind, are marked as such, with their reply id;
/// regular messages are not.
#[test]
fn service_messages_are_marked() {
    let tl::enums::Message::Service(mut pin) = tl_service(tl::enums::MessageAction::PinMessage)
    else {
        unreachable!()
    };
    pin.reply_to = Some(tl::enums::MessageReplyHeader::Header(
        tl::types::MessageReplyHeader {
            reply_to_scheduled: false,
            forum_topic: false,
            quote: false,
            reply_to_ephemeral: false,
            reply_to_msg_id: Some(3),
            reply_to_peer_id: None,
            reply_from: None,
            reply_media: None,
            reply_to_top_id: None,
            quote_text: None,
            quote_entities: None,
            quote_offset: None,
            todo_item_id: None,
            poll_option: None,
            quote_rich: None,
        },
    ));
    let pin = raw_message_json(&tl::enums::Message::Service(pin), &[raw_user(None)], &[]);
    assert_eq!(pin["service_message"], true);
    assert_eq!(pin["reply_to_message_id"], 3);
    let unknown = raw_message_json(
        &tl_service(tl::enums::MessageAction::Empty),
        &[raw_user(None)],
        &[],
    );
    assert_eq!(unknown["service_message"], true);
    let plain = raw_message_json(
        &tl::enums::Message::Message(bare_message(4, 42, "hi", false)),
        &[],
        &[],
    );
    assert!(plain.get("service_message").is_none());
}

/// Only the message and its chat and senders lose their nulls: other objects
/// keep them.
#[test]
fn envelopes_leave_out_the_nulls_of_a_message_and_its_peers() {
    let envelope = json!({
        "type": "new_message",
        "other": null,
        "message": {
            "id": 1,
            "caption": null,
            "outgoing": false,
            "chat": {"id": 5, "title": null},
            "from_user": {"id": 6, "username": null, "photo": {"small": null}},
            "sender_chat": null,
            "video": {"width": null},
            "entities": [{"url": null}],
        },
    });
    let expected = json!({
        "type": "new_message",
        "other": null,
        "message": {
            "id": 1,
            "outgoing": false,
            "chat": {"id": 5},
            "from_user": {"id": 6, "photo": {"small": null}},
            "video": {"width": null},
            "entities": [{"url": null}],
        },
    });
    Python::initialize();
    Python::attach(|py| {
        let dict = envelope_to_pyobject(py, &envelope).unwrap();
        let expected = value_to_pyobject(py, &expected).unwrap();
        assert!(dict.eq(expected).unwrap());
    });
}
