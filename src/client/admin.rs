//! Chat administration over the raw wire (DESIGN.md §2.3): the rights
//! builders the ban/restrict/promote methods apply — same calls as
//! grammers' builders, but with every `Updates` reply's peers ingested
//! instead of dropped.

use std::collections::HashMap;
use std::sync::Mutex;

use grammers_client::client::Client;
use grammers_client::peer::Peer;
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerKind, PeerRef};
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::{invocation_payload, peer_id_invalid, rpc_payload_name, PeerRefs};
use crate::client::peers::ingest_updates;

/// Banned rights with everything allowed — the base grammers' builder starts
/// from (taking a permission away means setting its flag to `true`).
pub(crate) fn all_allowed_banned_rights() -> tl::types::ChatBannedRights {
    tl::types::ChatBannedRights {
        view_messages: false,
        send_messages: false,
        send_media: false,
        send_stickers: false,
        send_gifs: false,
        send_games: false,
        send_inline: false,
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
        edit_rank: false,
        send_reactions: false,
        until_date: 0,
    }
}

/// Apply banned rights over the raw wire — `channels.editBanned` for
/// supergroups/channels, `messages.deleteChatUser` (a kick) for basic
/// groups with a full ban, the same calls grammers' `set_banned_rights`
/// builder makes — but with the `Updates` reply's peers ingested instead
/// of dropped on the floor.
pub(crate) async fn edit_banned_raw(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatBannedRights,
) -> Result<PeerRefs, Value> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = client
                .invoke(&tl::functions::channels::EditBanned {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                    banned_rights: tl::enums::ChatBannedRights::Rights(rights),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            Ok(ingest_updates(client, session, peers_full, &updates).await)
        }
        PeerKind::Chat => {
            if rights.view_messages {
                let updates = client
                    .invoke(&tl::functions::messages::DeleteChatUser {
                        chat_id: chat_ref.into(),
                        user_id: user_ref.into(),
                        revoke_history: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(ingest_updates(client, session, peers_full, &updates).await)
            } else {
                // Basic groups only support banning, exactly like grammers'
                // builder reports.
                Err(rpc_payload_name(400, "CHAT_INVALID", None))
            }
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}

/// Promote/demote over the raw wire — `channels.editAdmin` for
/// supergroups/channels, `messages.editChatAdmin` for basic groups — with
/// the `Updates` reply's peers ingested. `rank` is grammers' empty-badge
/// default.
pub(crate) async fn edit_admin_raw(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatAdminRights,
) -> Result<PeerRefs, Value> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = client
                .invoke(&tl::functions::channels::EditAdmin {
                    channel: chat_ref.into(),
                    user_id: user_ref.into(),
                    admin_rights: tl::enums::ChatAdminRights::Rights(rights),
                    rank: Some(String::new()),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            Ok(ingest_updates(client, session, peers_full, &updates).await)
        }
        PeerKind::Chat => {
            // Same promotion test as grammers' builder: any right granted
            // makes the member an admin.
            let promote = rights.anonymous
                || rights.change_info
                || rights.post_messages
                || rights.edit_messages
                || rights.delete_messages
                || rights.ban_users
                || rights.invite_users
                || rights.pin_messages
                || rights.add_admins
                || rights.manage_call;
            let _ = client
                .invoke(&tl::functions::messages::EditChatAdmin {
                    chat_id: chat_ref.into(),
                    user_id: user_ref.into(),
                    is_admin: promote,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            // `messages.editChatAdmin` returns a bare `Bool` — no peer lists
            // ride along.
            Ok(Vec::new())
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}
