//! User-account login over the raw wire (DESIGN.md §9, M3): the shared
//! completion of `auth.signIn`/`check_password` and the Bot-API-style
//! sent-code type names.

use std::collections::HashMap;
use std::sync::Mutex;

use grammers_client::client::Client;
use grammers_client::peer::{Peer, User};
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerInfo, UpdateState, UpdatesState};
// `SqliteSession`'s `cache_peer`/`set_update_state` — the same calls
// grammers' login makes against the session.
use grammers_session::Session as _;
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::PeerRefs;
use crate::client::peers::ingest_peers;
use crate::convert::user_json;

/// Finish a user login the way grammers' `complete_login` does (§9, M3 — the
/// user-auth counterpart of what `bot_sign_in` does internally): seed the
/// update state from `updates.getState`, cache the signed-in self user into
/// the session with `is_self`, and return it.
pub(crate) async fn complete_user_login(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    user: tl::enums::User,
) -> Result<(Value, PeerRefs), Value> {
    let update_state = client
        .invoke(&tl::functions::updates::GetState {})
        .await
        .ok();
    let _ = update_state;

    let user = User::from_raw(client, user);
    let refs = ingest_peers(session, peers_full, &[Peer::User(user.clone())]).await;

    // The self peer is what "me" / "self" resolves to, and it needs the
    // session-cached `is_self` marker grammers' login sets (a plain
    // `cache_peer` through `ingest_peers` misses it).
    if let Ok(Some(peer_ref)) = user.to_ref().await {
        let info = PeerInfo::User {
            id: user.id().bare_id_unchecked(),
            auth: Some(peer_ref.auth),
            bot: Some(user.is_bot()),
            is_self: Some(true),
        };
        let _ = session.cache_peer(&info).await;
    }

    if let Some(tl::enums::updates::State::State(state)) = update_state {
        let _ = session
            .set_update_state(UpdateState::All(UpdatesState {
                pts: state.pts,
                qts: state.qts,
                date: state.date,
                seq: state.seq,
                channels: Vec::new(),
            }))
            .await;
    }

    Ok((user_json(&user), refs))
}

/// A `auth.SentCodeType` as its Bot-API-style name (Pyrogram's
/// `SentCodeType` values).
pub(crate) fn sent_code_type(ty: &tl::enums::auth::SentCodeType) -> &'static str {
    match ty {
        tl::enums::auth::SentCodeType::App(_) => "app",
        tl::enums::auth::SentCodeType::Sms(_) => "sms",
        tl::enums::auth::SentCodeType::Call(_) => "call",
        tl::enums::auth::SentCodeType::FlashCall(_) => "flash_call",
        tl::enums::auth::SentCodeType::MissedCall(_) => "missed_call",
        tl::enums::auth::SentCodeType::EmailCode(_) => "email_code",
        tl::enums::auth::SentCodeType::SetUpEmailRequired(_) => "email_setup_required",
        tl::enums::auth::SentCodeType::FragmentSms(_) => "fragment_sms",
        tl::enums::auth::SentCodeType::FirebaseSms(_) => "firebase_sms",
        tl::enums::auth::SentCodeType::SmsWord(_) => "sms_word",
        tl::enums::auth::SentCodeType::SmsPhrase(_) => "sms_phrase",
    }
}
