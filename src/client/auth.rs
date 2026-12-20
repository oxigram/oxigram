//! User-account login helpers: the completion shared by `sign_in_user`
//! and the sent-code type names.

use grammers_client::peer::{Peer, User};
use grammers_session::Session as _;
use grammers_session::types::{PeerInfo, UpdateState, UpdatesState};
use grammers_tl_types as tl;
use serde_json::Value;

use crate::client::bridge::CoreResult;
use crate::client::context::Ctx;
use crate::convert::user_json;

/// Finish a user login as grammers' `complete_login` does: seed the update
/// state, cache the self user with `is_self`, and return it as schema `user`.
pub(crate) async fn complete_user_login(ctx: &Ctx, user: tl::enums::User) -> CoreResult<Value> {
    let update_state = ctx
        .client
        .invoke(&tl::functions::updates::GetState {})
        .await
        .ok();

    let user = User::from_raw(&ctx.client, user);
    ctx.ingest_peers(&[Peer::User(user.clone())]).await;

    // "me"/"self" resolve through the `is_self` marker, which
    // `ingest_peers` does not set.
    if let Ok(Some(peer_ref)) = user.to_ref().await {
        let info = PeerInfo::User {
            id: user.id().bare_id_unchecked(),
            auth: Some(peer_ref.auth),
            bot: Some(user.is_bot()),
            is_self: Some(true),
        };
        let _ = ctx.session.cache_peer(info).await;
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

/// A sent login code as `{"phone_code_hash", "type", "next_type",
/// "timeout"}` (Pyrogram's `SentCode`).
pub(crate) fn sent_code_json(code: &tl::types::auth::SentCode) -> Value {
    serde_json::json!({
        "phone_code_hash": code.phone_code_hash,
        "type": sent_code_type(&code.r#type),
        "next_type": code.next_type.as_ref().map(next_code_type),
        "timeout": code.timeout,
    })
}

/// The `auth.CodeType` a resend would use, as Pyrogram's `NextCodeType`.
fn next_code_type(ty: &tl::enums::auth::CodeType) -> &'static str {
    match ty {
        tl::enums::auth::CodeType::Sms => "sms",
        tl::enums::auth::CodeType::Call => "call",
        tl::enums::auth::CodeType::FlashCall => "flash_call",
        tl::enums::auth::CodeType::MissedCall => "missed_call",
        tl::enums::auth::CodeType::FragmentSms => "fragment_sms",
    }
}

/// A `auth.SentCodeType` as its Bot-API-style name (Pyrogram's
/// `SentCodeType` values).
fn sent_code_type(ty: &tl::enums::auth::SentCodeType) -> &'static str {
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
