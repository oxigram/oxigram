//! Bots, communities and TON (past Pyrogram 2.0.106): the managed-bot,
//! community and TON-wallet-transfer service messages.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::*;

/// A community as schema `community` (the Bot API's `Community`): its id
/// and, when the reply carried it, its name.
pub(crate) fn community_json(community_id: i64, chats: &[tl::enums::Chat]) -> Value {
    let name = match find_chat(chats, community_id) {
        Some(tl::enums::Chat::Community(c)) => Some(c.title.as_str()),
        Some(tl::enums::Chat::CommunityForbidden(c)) => Some(c.title.as_str()),
        _ => None,
    };
    json!({"id": community_id, "name": name})
}

/// The `(service kind, value)` of a bot, community or TON action.
pub(crate) fn action_fields(
    action: &tl::enums::MessageAction,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Option<(&'static str, Value)> {
    use tl::enums::MessageAction as A;
    Some(match action {
        A::ManagedBotCreated(a) => (
            "managed_bot_created",
            json!({"bot": user_or_stub(users, a.bot_id)}),
        ),
        A::ChangeCommunity(a) => match a.community_id {
            Some(id) => (
                "community_chat_added",
                json!({"community": community_json(id, chats)}),
            ),
            None => ("community_chat_removed", json!({})),
        },
        A::ChatJoinedViaCommunity(a) => (
            "community_chat_joined",
            json!({"community": community_json(a.community_id, chats)}),
        ),
        A::GramTransfer(a) => (
            "ton_wallet_transfer",
            json!({
                "transaction_id": a.transaction_id,
                "peer_address": a.peer_address,
                "amount": a.amount.to_string(),
                // an encrypted comment is left out
                "comment": if a.comment_encrypted { None } else { a.comment.as_deref() },
            }),
        ),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bot_and_community_services() {
        use tl::enums::MessageAction as A;
        let (kind, value) = action_fields(
            &A::ManagedBotCreated(tl::types::MessageActionManagedBotCreated { bot_id: 5 }),
            &[],
            &[],
        )
        .unwrap();
        assert_eq!(kind, "managed_bot_created");
        assert_eq!(value["bot"]["id"], 5);

        let community = tl::enums::Chat::CommunityForbidden(tl::types::CommunityForbidden {
            id: 77,
            access_hash: None,
            title: "Hub".into(),
        });
        let (kind, value) = action_fields(
            &A::ChangeCommunity(tl::types::MessageActionChangeCommunity {
                community_id: Some(77),
            }),
            &[],
            std::slice::from_ref(&community),
        )
        .unwrap();
        assert_eq!(kind, "community_chat_added");
        assert_eq!(value["community"], json!({"id": 77, "name": "Hub"}));
        let (kind, _) = action_fields(
            &A::ChangeCommunity(tl::types::MessageActionChangeCommunity { community_id: None }),
            &[],
            &[],
        )
        .unwrap();
        assert_eq!(kind, "community_chat_removed");
        let (kind, value) = action_fields(
            &A::ChatJoinedViaCommunity(tl::types::MessageActionChatJoinedViaCommunity {
                community_id: 78,
            }),
            &[],
            &[community],
        )
        .unwrap();
        assert_eq!(kind, "community_chat_joined");
        assert_eq!(value["community"], json!({"id": 78, "name": null}));
    }

    #[test]
    fn ton_wallet_transfers() {
        let transfer = |encrypted| {
            tl::enums::MessageAction::GramTransfer(tl::types::MessageActionGramTransfer {
                onramp_provider_name: None,
                comment_encrypted: encrypted,
                amount: 1_500_000_000,
                peer_address: "UQAbc".into(),
                transaction_id: "tx1".into(),
                comment: Some("thanks".into()),
            })
        };
        let (kind, value) = action_fields(&transfer(false), &[], &[]).unwrap();
        assert_eq!(kind, "ton_wallet_transfer");
        assert_eq!(value["amount"], "1500000000");
        assert_eq!(value["peer_address"], "UQAbc");
        assert_eq!(value["transaction_id"], "tx1");
        assert_eq!(value["comment"], "thanks");
        let (_, value) = action_fields(&transfer(true), &[], &[]).unwrap();
        assert_eq!(value["comment"], Value::Null);
    }
}
