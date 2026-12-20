//! Reading messages (past Pyrogram 2.0.106): who reacted with what,
//! translations, voice transcriptions and fact checks.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::checklists::{peer_user_or_chat, text_with_entities};
use super::reactions::reaction_json;
use super::*;

/// A fact check as schema `fact_check` (its text, entities and the country
/// it applies to); `null` while it has no text (one Telegram is still to
/// fetch).
pub(crate) fn fact_check_json(fact_check: &tl::enums::FactCheck) -> Value {
    let tl::enums::FactCheck::Check(check) = fact_check;
    let Some(text) = &check.text else {
        return Value::Null;
    };
    let (text, entities) = text_with_entities(text);
    versioned(json!({
        "text": text,
        "entities": entities,
        "country": check.country,
    }))
}

/// A page of a message's reactions as `{"count", "reactors",
/// "next_offset"}`, each reactor a schema `message_reactor` (who, with
/// what, when). Paid reactions are left out.
pub(crate) fn message_reactors_json(list: &tl::enums::messages::MessageReactionsList) -> Value {
    let tl::enums::messages::MessageReactionsList::List(list) = list;
    let reactors: Vec<Value> = list
        .reactions
        .iter()
        .filter_map(|tl::enums::MessagePeerReaction::Reaction(r)| {
            let (user, chat) = peer_user_or_chat(&r.peer_id, &list.users, &list.chats);
            Some(versioned(json!({
                "user": user,
                "chat": chat,
                "reaction": reaction_json(&r.reaction)?,
                "date": r.date,
                "is_big": r.big,
                "is_unread": r.unread,
                "is_outgoing": r.my,
            })))
        })
        .collect();
    json!({
        "count": list.count,
        "reactors": reactors,
        "next_offset": list.next_offset.as_deref().filter(|offset| !offset.is_empty()),
    })
}

/// Translations as a list of schema `translated_text`, in the order asked.
pub(crate) fn translated_texts_json(result: &tl::enums::messages::TranslatedText) -> Value {
    let tl::enums::messages::TranslatedText::TranslateResult(result) = result;
    let texts: Vec<Value> = result
        .result
        .iter()
        .map(|text| {
            let (text, entities) = text_with_entities(text);
            versioned(json!({"text": text, "entities": entities}))
        })
        .collect();
    Value::from(texts)
}

/// A voice or video transcription as schema `transcribed_audio`.
pub(crate) fn transcribed_audio_json(audio: &tl::enums::messages::TranscribedAudio) -> Value {
    let tl::enums::messages::TranscribedAudio::Audio(audio) = audio;
    versioned(json!({
        "transcription_id": audio.transcription_id.to_string(),
        "text": audio.text,
        "is_pending": audio.pending,
        "trial_remains_num": audio.trial_remains_num,
        "trial_remains_until_date": audio.trial_remains_until_date,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn text(text: &str) -> tl::enums::TextWithEntities {
        tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
            text: text.into(),
            entities: vec![],
        })
    }

    #[test]
    fn fact_checks_need_a_text() {
        let check = |text: Option<tl::enums::TextWithEntities>| {
            fact_check_json(&tl::enums::FactCheck::Check(tl::types::FactCheck {
                need_check: text.is_none(),
                country: text.as_ref().map(|_| "US".into()),
                text,
                hash: 1,
            }))
        };
        assert!(check(None).is_null());
        let value = check(Some(text("Misleading")));
        assert_eq!(value["text"], "Misleading");
        assert_eq!(value["country"], "US");
        assert!(value["entities"].is_null());
    }

    #[test]
    fn messages_carry_their_fact_check() {
        let mut message = super::super::tests::tl_message(
            1,
            "claim",
            tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 5 }),
            None,
            false,
        );
        assert!(raw_message_json(&message, &[], &[])["fact_check"].is_null());
        if let tl::enums::Message::Message(m) = &mut message {
            m.factcheck = Some(tl::enums::FactCheck::Check(tl::types::FactCheck {
                need_check: false,
                country: Some("DE".into()),
                text: Some(text("Context")),
                hash: 3,
            }));
        }
        let value = raw_message_json(&message, &[], &[]);
        assert_eq!(value["fact_check"]["text"], "Context");
        assert_eq!(value["fact_check"]["country"], "DE");
    }

    #[test]
    fn reactors() {
        let list = tl::enums::messages::MessageReactionsList::List(
            tl::types::messages::MessageReactionsList {
                count: 2,
                reactions: vec![
                    tl::enums::MessagePeerReaction::Reaction(tl::types::MessagePeerReaction {
                        big: true,
                        unread: false,
                        my: true,
                        peer_id: tl::enums::Peer::User(tl::types::PeerUser { user_id: 42 }),
                        date: 100,
                        reaction: tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                            emoticon: "👍".into(),
                        }),
                    }),
                    tl::enums::MessagePeerReaction::Reaction(tl::types::MessagePeerReaction {
                        big: false,
                        unread: true,
                        my: false,
                        peer_id: tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 5 }),
                        date: 50,
                        reaction: tl::enums::Reaction::CustomEmoji(
                            tl::types::ReactionCustomEmoji { document_id: 9 },
                        ),
                    }),
                ],
                chats: vec![],
                users: vec![],
                next_offset: Some("n".into()),
            },
        );
        let value = message_reactors_json(&list);
        assert_eq!(value["count"], 2);
        assert_eq!(value["next_offset"], "n");
        let first = &value["reactors"][0];
        assert_eq!(first["user"]["id"], 42);
        assert!(first["chat"].is_null());
        assert_eq!(first["reaction"], json!({"emoji": "👍"}));
        assert_eq!(
            (first["is_big"].clone(), first["is_outgoing"].clone()),
            (json!(true), json!(true))
        );
        let second = &value["reactors"][1];
        assert_eq!(second["chat"]["id"], -1000000000005i64);
        assert_eq!(second["reaction"], json!({"custom_emoji_id": 9}));
    }

    #[test]
    fn translations_and_transcriptions() {
        let texts = translated_texts_json(&tl::enums::messages::TranslatedText::TranslateResult(
            tl::types::messages::TranslateResult {
                result: vec![text("Hola"), text("Adiós")],
            },
        ));
        assert_eq!(texts[1]["text"], "Adiós");
        let audio = transcribed_audio_json(&tl::enums::messages::TranscribedAudio::Audio(
            tl::types::messages::TranscribedAudio {
                pending: true,
                transcription_id: 77,
                text: "hello".into(),
                trial_remains_num: Some(2),
                trial_remains_until_date: Some(500),
            },
        ));
        assert_eq!(audio["transcription_id"], "77");
        assert_eq!(audio["is_pending"], true);
        assert_eq!(audio["trial_remains_num"], 2);
    }
}
