//! User-account login over the raw wire: the shared
//! completion of `auth.signIn`/`check_password` and the Bot-API-style
//! sent-code type names.

use grammers_client::peer::{Peer, User};
use grammers_session::types::{PeerInfo, UpdateState, UpdatesState};
// `SqliteSession`'s `cache_peer`/`set_update_state` — the same calls
// grammers' login makes against the session.
use grammers_session::Session as _;
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::CoreResult;
use crate::client::context::Ctx;
use crate::convert::user_json;

/// Finish a user login the way grammers' `complete_login` does (the
/// user-auth counterpart of what `bot_sign_in` does internally): seed the
/// update state from `updates.getState`, cache the signed-in self user into
/// the session with `is_self`, and return it.
pub(crate) async fn complete_user_login(ctx: &Ctx, user: tl::enums::User) -> CoreResult<Value> {
    let update_state = ctx
        .client
        .invoke(&tl::functions::updates::GetState {})
        .await
        .ok();
    let _ = update_state;

    let user = User::from_raw(&ctx.client, user);
    ctx.ingest_peers(&[Peer::User(user.clone())]).await;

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
        let _ = ctx.session.cache_peer(&info).await;
    }

    if let Some(tl::enums::updates::State::State(state)) = update_state {
        let _ = ctx
            .session
            .set_update_state(UpdateState::All(UpdatesState {
                pts: state.pts,
                qts: state.qts,
                date: state.date,
                seq: state.seq,
                channels: Vec::new(),
            }))
            .await;
    }

    Ok(user_json(&user))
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
