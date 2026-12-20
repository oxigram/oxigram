//! Saved Messages (past Pyrogram 2.0.106): the chats saved messages came
//! from, and the reaction tags that label saved messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::reactions::reaction_json;
use super::*;

/// A page of the Saved Messages dialogs as a list of schema `saved_dialog`:
/// the chat the messages came from, the newest of them and whether it is
/// pinned. Channel direct-message topics (`monoForumDialog`) are left out.
pub(crate) fn saved_dialogs_json(dialogs: &tl::enums::messages::SavedDialogs) -> Value {
    let (dialogs, messages, users, chats) = match dialogs {
        tl::enums::messages::SavedDialogs::Dialogs(d) => {
            (&d.dialogs, &d.messages, &d.users, &d.chats)
        }
        tl::enums::messages::SavedDialogs::Slice(d) => {
            (&d.dialogs, &d.messages, &d.users, &d.chats)
        }
        tl::enums::messages::SavedDialogs::NotModified(_) => return json!([]),
    };
    let list: Vec<Value> = dialogs
        .iter()
        .filter_map(|dialog| match dialog {
            tl::enums::SavedDialog::Dialog(d) => Some(d),
            tl::enums::SavedDialog::MonoForumDialog(_) => None,
        })
        .map(|dialog| {
            let top_message = messages
                .iter()
                .find(|message| {
                    let id = match message {
                        tl::enums::Message::Message(m) => m.id,
                        tl::enums::Message::Service(m) => m.id,
                        tl::enums::Message::Empty(m) => m.id,
                    };
                    id == dialog.top_message
                })
                .map(|message| raw_message_json(message, users, chats))
                .unwrap_or(Value::Null);
            versioned(json!({
                "chat": raw_peer_chat_json(&dialog.peer, users, chats),
                "top_message": top_message,
                "is_pinned": dialog.pinned,
            }))
        })
        .collect();
    Value::from(list)
}

/// The account's saved-message reaction tags as a list of schema
/// `saved_reaction_tag`: the reaction, its title and how many messages it
/// labels. Paid reactions are left out.
pub(crate) fn saved_reaction_tags_json(tags: &tl::enums::messages::SavedReactionTags) -> Value {
    let tl::enums::messages::SavedReactionTags::Tags(tags) = tags else {
        return json!([]);
    };
    let list: Vec<Value> = tags
        .tags
        .iter()
        .filter_map(|tl::enums::SavedReactionTag::Tag(tag)| {
            Some(versioned(json!({
                "reaction": reaction_json(&tag.reaction)?,
                "title": tag.title,
                "count": tag.count,
            })))
        })
        .collect();
    Value::from(list)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn saved_dialogs_pair_their_top_message() {
        let dialogs =
            tl::enums::messages::SavedDialogs::Dialogs(tl::types::messages::SavedDialogs {
                dialogs: vec![tl::enums::SavedDialog::Dialog(tl::types::SavedDialog {
                    pinned: true,
                    peer: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 5 }),
                    top_message: 9,
                })],
                messages: vec![tl::enums::Message::Empty(tl::types::MessageEmpty {
                    peer_id: None,
                    id: 9,
                })],
                chats: vec![],
                users: vec![],
            });
        let value = saved_dialogs_json(&dialogs);
        assert_eq!(value[0]["chat"]["id"], -1000000000005i64);
        assert_eq!(value[0]["is_pinned"], true);
        assert!(!value[0]["top_message"].is_null());
    }

    #[test]
    fn saved_reaction_tags() {
        let tags =
            tl::enums::messages::SavedReactionTags::Tags(tl::types::messages::SavedReactionTags {
                tags: vec![
                    tl::enums::SavedReactionTag::Tag(tl::types::SavedReactionTag {
                        reaction: tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                            emoticon: "👍".into(),
                        }),
                        title: Some("Good".into()),
                        count: 3,
                    }),
                    tl::enums::SavedReactionTag::Tag(tl::types::SavedReactionTag {
                        reaction: tl::enums::Reaction::Paid,
                        title: None,
                        count: 1,
                    }),
                ],
                hash: 0,
            });
        assert_eq!(
            saved_reaction_tags_json(&tags),
            json!([{"v": 1, "reaction": {"emoji": "👍"}, "title": "Good", "count": 3}])
        );
    }
}
