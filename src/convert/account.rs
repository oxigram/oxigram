//! A user account's own settings past Pyrogram 2.0.106: quick replies,
//! connected business bots, contacts' birthdays and privacy settings.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::business::business_bot_rights_json;
use super::full_chat::{accepted_gift_types_json, birthdate_json};
use super::*;

/// The id of a message of any kind.
fn message_id(message: &tl::enums::Message) -> i32 {
    match message {
        tl::enums::Message::Message(m) => m.id,
        tl::enums::Message::Service(m) => m.id,
        tl::enums::Message::Empty(m) => m.id,
    }
}

/// The account's quick replies as a list of schema `quick_reply_shortcut`
/// (TDLib's `quickReplyShortcut`): id, name, first message and how many
/// messages it sends.
pub(crate) fn quick_replies_json(replies: &tl::enums::messages::QuickReplies) -> Value {
    let tl::enums::messages::QuickReplies::Replies(replies) = replies else {
        return json!([]);
    };
    let list: Vec<Value> = replies
        .quick_replies
        .iter()
        .map(|tl::enums::QuickReply::Reply(reply)| {
            let first_message = replies
                .messages
                .iter()
                .find(|message| message_id(message) == reply.top_message)
                .map(|message| raw_message_json(message, &replies.users, &replies.chats))
                .unwrap_or(Value::Null);
            versioned(json!({
                "id": reply.shortcut_id,
                "name": reply.shortcut,
                "first_message": first_message,
                "message_count": reply.count,
            }))
        })
        .collect();
    Value::from(list)
}

/// The chats a connected bot manages as schema `business_recipients`
/// (TDLib's `businessRecipients`); user ids are their chat ids.
fn bot_recipients_json(recipients: &tl::enums::BusinessBotRecipients) -> Value {
    let tl::enums::BusinessBotRecipients::Recipients(r) = recipients;
    json!({
        "chat_ids": r.users.clone().unwrap_or_default(),
        "excluded_chat_ids": r.exclude_users.clone().unwrap_or_default(),
        "select_existing_chats": r.existing_chats,
        "select_new_chats": r.new_chats,
        "select_contacts": r.contacts,
        "select_non_contacts": r.non_contacts,
        "exclude_selected_chats": r.exclude_selected,
    })
}

/// The bots connected to the account as a list of schema
/// `business_connected_bot` (TDLib's `businessConnectedBot`).
pub(crate) fn connected_bots_json(bots: &tl::enums::account::ConnectedBots) -> Value {
    let tl::enums::account::ConnectedBots::Bots(bots) = bots;
    let list: Vec<Value> = bots
        .connected_bots
        .iter()
        .map(|tl::enums::ConnectedBot::Bot(bot)| {
            versioned(json!({
                "bot": user_or_stub(&bots.users, bot.bot_id),
                "recipients": bot_recipients_json(&bot.recipients),
                "rights": business_bot_rights_json(&bot.rights),
            }))
        })
        .collect();
    Value::from(list)
}

/// The contacts with a birthday today or soon as a list of schema
/// `close_birthday_user` (TDLib's `closeBirthdayUser`).
pub(crate) fn contact_birthdays_json(reply: &tl::enums::contacts::ContactBirthdays) -> Value {
    let tl::enums::contacts::ContactBirthdays::Birthdays(reply) = reply;
    let list: Vec<Value> = reply
        .contacts
        .iter()
        .map(|tl::enums::ContactBirthday::Birthday(contact)| {
            versioned(json!({
                "user": user_or_stub(&reply.users, contact.contact_id),
                "birthdate": birthdate_json(&contact.birthday),
            }))
        })
        .collect();
    Value::from(list)
}

/// A chat a privacy rule names, by its marked id: a channel when the reply
/// says so, else a basic group.
fn rule_chat_id(chat_id: i64, chats: &[tl::enums::Chat]) -> i64 {
    match find_chat(chats, chat_id) {
        Some(tl::enums::Chat::Channel(_) | tl::enums::Chat::ChannelForbidden(_)) => {
            marked_channel_id(chat_id)
        }
        _ => marked_chat_id(chat_id),
    }
}

/// A privacy setting's rules as a list of schema `privacy_rule`, each
/// with its `type` and the users or chats it names.
pub(crate) fn privacy_rules_json(rules: &tl::enums::account::PrivacyRules) -> Value {
    use tl::enums::PrivacyRule as R;
    let tl::enums::account::PrivacyRules::Rules(reply) = rules;
    let chat_ids = |ids: &[i64]| -> Vec<i64> {
        ids.iter()
            .map(|&id| rule_chat_id(id, &reply.chats))
            .collect()
    };
    let list: Vec<Value> = reply
        .rules
        .iter()
        .map(|rule| match rule {
            R::PrivacyValueAllowAll => json!({"type": "allow_all"}),
            R::PrivacyValueAllowContacts => json!({"type": "allow_contacts"}),
            R::PrivacyValueAllowCloseFriends => json!({"type": "allow_close_friends"}),
            R::PrivacyValueAllowPremium => json!({"type": "allow_premium"}),
            R::PrivacyValueAllowBots => json!({"type": "allow_bots"}),
            R::PrivacyValueDisallowAll => json!({"type": "disallow_all"}),
            R::PrivacyValueDisallowContacts => json!({"type": "disallow_contacts"}),
            R::PrivacyValueDisallowBots => json!({"type": "disallow_bots"}),
            R::PrivacyValueAllowUsers(r) => json!({"type": "allow_users", "user_ids": r.users}),
            R::PrivacyValueDisallowUsers(r) => {
                json!({"type": "disallow_users", "user_ids": r.users})
            }
            R::PrivacyValueAllowChatParticipants(r) => {
                json!({"type": "allow_chats", "chat_ids": chat_ids(&r.chats)})
            }
            R::PrivacyValueDisallowChatParticipants(r) => {
                json!({"type": "disallow_chats", "chat_ids": chat_ids(&r.chats)})
            }
        })
        .collect();
    Value::from(list)
}

/// The account's global privacy settings as schema
/// `global_privacy_settings`.
pub(crate) fn global_privacy_settings_json(settings: &tl::enums::GlobalPrivacySettings) -> Value {
    let tl::enums::GlobalPrivacySettings::Settings(s) = settings;
    versioned(json!({
        "archive_and_mute_new_chats_from_unknown_users": s.archive_and_mute_new_noncontact_peers,
        "keep_unmuted_chats_archived": s.keep_archived_unmuted,
        "keep_chats_from_folders_archived": s.keep_archived_folders,
        "hide_read_marks": s.hide_read_marks,
        "new_chats_require_premium": s.new_noncontact_peers_require_premium,
        "incoming_paid_message_star_count": s.noncontact_peers_paid_stars.unwrap_or(0),
        "show_gift_button": s.display_gifts_button,
        "accepted_gift_types": accepted_gift_types_json(s.disallowed_gifts.as_ref()),
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::convert::tests::{raw_user, tl_message};

    #[test]
    fn quick_replies_pair_their_first_message() {
        let replies =
            tl::enums::messages::QuickReplies::Replies(tl::types::messages::QuickReplies {
                quick_replies: vec![tl::enums::QuickReply::Reply(tl::types::QuickReply {
                    shortcut_id: 3,
                    shortcut: "hello".into(),
                    top_message: 9,
                    count: 2,
                })],
                messages: vec![tl_message(
                    9,
                    "Hi there!",
                    tl::enums::Peer::User(tl::types::PeerUser { user_id: 1 }),
                    None,
                    true,
                )],
                chats: vec![],
                users: vec![],
            });
        let value = quick_replies_json(&replies);
        assert_eq!(value[0]["id"], 3);
        assert_eq!(value[0]["name"], "hello");
        assert_eq!(value[0]["message_count"], 2);
        assert_eq!(value[0]["first_message"]["text"], "Hi there!");
        assert_eq!(
            quick_replies_json(&tl::enums::messages::QuickReplies::NotModified),
            json!([])
        );
    }

    #[test]
    fn connected_bots_carry_recipients_and_rights() {
        let bots = tl::enums::account::ConnectedBots::Bots(tl::types::account::ConnectedBots {
            connected_bots: vec![tl::enums::ConnectedBot::Bot(tl::types::ConnectedBot {
                bot_id: 42,
                recipients: tl::enums::BusinessBotRecipients::Recipients(
                    tl::types::BusinessBotRecipients {
                        existing_chats: true,
                        new_chats: false,
                        contacts: false,
                        non_contacts: false,
                        exclude_selected: false,
                        users: None,
                        exclude_users: Some(vec![7]),
                    },
                ),
                rights: tl::enums::BusinessBotRights::Rights(tl::types::BusinessBotRights {
                    reply: true,
                    read_messages: false,
                    delete_sent_messages: false,
                    delete_received_messages: false,
                    edit_name: false,
                    edit_bio: false,
                    edit_profile_photo: false,
                    edit_username: false,
                    view_gifts: false,
                    sell_gifts: false,
                    change_gift_settings: false,
                    transfer_and_upgrade_gifts: false,
                    transfer_stars: false,
                    manage_stories: false,
                }),
                device: None,
                date: None,
                location: None,
            })],
            users: vec![],
        });
        let value = connected_bots_json(&bots);
        assert_eq!(value[0]["bot"]["id"], 42);
        assert_eq!(value[0]["recipients"]["select_existing_chats"], true);
        assert_eq!(value[0]["recipients"]["excluded_chat_ids"], json!([7]));
        assert_eq!(value[0]["recipients"]["chat_ids"], json!([]));
        assert_eq!(value[0]["rights"]["can_reply"], true);
    }

    #[test]
    fn birthdays_pair_users_and_dates() {
        let reply = tl::enums::contacts::ContactBirthdays::Birthdays(
            tl::types::contacts::ContactBirthdays {
                contacts: vec![tl::enums::ContactBirthday::Birthday(
                    tl::types::ContactBirthday {
                        contact_id: 1,
                        birthday: tl::enums::Birthday::Birthday(tl::types::Birthday {
                            day: 3,
                            month: 4,
                            year: None,
                        }),
                    },
                )],
                users: vec![raw_user(None)],
            },
        );
        let value = contact_birthdays_json(&reply);
        assert_eq!(
            value[0]["birthdate"],
            json!({"day": 3, "month": 4, "year": null})
        );
        assert_eq!(value[0]["user"]["v"], 1);
    }

    #[test]
    fn privacy_rules_mark_their_chats() {
        use crate::convert::tests::{tl_channel, tl_group};
        let rules = tl::enums::account::PrivacyRules::Rules(tl::types::account::PrivacyRules {
            rules: vec![
                tl::enums::PrivacyRule::PrivacyValueAllowContacts,
                tl::enums::PrivacyRule::PrivacyValueAllowUsers(tl::types::PrivacyValueAllowUsers {
                    users: vec![5],
                }),
                tl::enums::PrivacyRule::PrivacyValueDisallowChatParticipants(
                    tl::types::PrivacyValueDisallowChatParticipants { chats: vec![9, 12] },
                ),
            ],
            chats: vec![tl_channel(9, "c", true), tl_group(12, "g")],
            users: vec![],
        });
        assert_eq!(
            privacy_rules_json(&rules),
            json!([
                {"type": "allow_contacts"},
                {"type": "allow_users", "user_ids": [5]},
                {"type": "disallow_chats", "chat_ids": [-1_000_000_000_009_i64, -12]},
            ])
        );
    }

    #[test]
    fn global_privacy_settings_read_paid_messages_and_gifts() {
        let settings =
            tl::enums::GlobalPrivacySettings::Settings(tl::types::GlobalPrivacySettings {
                archive_and_mute_new_noncontact_peers: true,
                keep_archived_unmuted: false,
                keep_archived_folders: false,
                hide_read_marks: true,
                new_noncontact_peers_require_premium: false,
                display_gifts_button: false,
                noncontact_peers_paid_stars: Some(25),
                disallowed_gifts: None,
            });
        let value = global_privacy_settings_json(&settings);
        assert_eq!(value["archive_and_mute_new_chats_from_unknown_users"], true);
        assert_eq!(value["hide_read_marks"], true);
        assert_eq!(value["incoming_paid_message_star_count"], 25);
        assert_eq!(value["accepted_gift_types"]["unique_gifts"], true);
    }
}
