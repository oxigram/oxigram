//! Reactions as Pyrogram's `Reaction` (an emoji or a custom emoji id),
//! with counts on messages and as the set a chat allows.

use grammers_tl_types as tl;
use serde_json::{json, Value};

/// One reaction as `{"emoji"}` or `{"custom_emoji_id"}`; `None` for the
/// empty and paid ones, which Pyrogram does not know.
pub(crate) fn reaction_json(reaction: &tl::enums::Reaction) -> Option<Value> {
    match reaction {
        tl::enums::Reaction::Emoji(r) => Some(json!({"emoji": r.emoticon})),
        tl::enums::Reaction::CustomEmoji(r) => Some(json!({"custom_emoji_id": r.document_id})),
        tl::enums::Reaction::Empty | tl::enums::Reaction::Paid => None,
    }
}

/// A message's reactions as `{"reactions": [{..., "count", "chosen_order"}]}`.
pub(crate) fn message_reactions_json(reactions: &tl::enums::MessageReactions) -> Value {
    let tl::enums::MessageReactions::Reactions(reactions) = reactions;
    let counted: Vec<Value> = reactions
        .results
        .iter()
        .filter_map(|tl::enums::ReactionCount::Count(count)| {
            let mut reaction = reaction_json(&count.reaction)?;
            reaction["count"] = json!(count.count);
            reaction["chosen_order"] = json!(count.chosen_order);
            Some(reaction)
        })
        .collect();
    json!({"reactions": counted})
}

/// The reactions a chat allows, as Pyrogram's `ChatReactions`; `null`
/// when it allows none.
pub(crate) fn chat_reactions_json(reactions: &tl::enums::ChatReactions) -> Value {
    match reactions {
        tl::enums::ChatReactions::All(all) => {
            json!({"all_are_enabled": true, "allow_custom_emoji": all.allow_custom})
        }
        tl::enums::ChatReactions::Some(some) => json!({
            "reactions": some.reactions.iter().filter_map(reaction_json).collect::<Vec<_>>(),
        }),
        tl::enums::ChatReactions::None => Value::Null,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reactions_and_their_counts() {
        let reactions = tl::enums::MessageReactions::Reactions(tl::types::MessageReactions {
            min: false,
            can_see_list: false,
            reactions_as_tags: false,
            results: vec![
                tl::enums::ReactionCount::Count(tl::types::ReactionCount {
                    chosen_order: Some(0),
                    reaction: tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                        emoticon: "👍".into(),
                    }),
                    count: 3,
                }),
                tl::enums::ReactionCount::Count(tl::types::ReactionCount {
                    chosen_order: None,
                    reaction: tl::enums::Reaction::Paid,
                    count: 1,
                }),
            ],
            recent_reactions: None,
            top_reactors: None,
        });
        assert_eq!(
            message_reactions_json(&reactions),
            json!({"reactions": [{"emoji": "👍", "count": 3, "chosen_order": 0}]})
        );
        let allowed = tl::enums::ChatReactions::Some(tl::types::ChatReactionsSome {
            reactions: vec![tl::enums::Reaction::CustomEmoji(
                tl::types::ReactionCustomEmoji { document_id: 9 },
            )],
        });
        assert_eq!(
            chat_reactions_json(&allowed),
            json!({"reactions": [{"custom_emoji_id": 9}]})
        );
        assert!(chat_reactions_json(&tl::enums::ChatReactions::None).is_null());
    }
}
