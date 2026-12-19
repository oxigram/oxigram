//! `PyClient::sign_in_bot` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Sign in as a bot. Returns the bot user JSON, or None if already signed in.
    ///
    /// Kept on grammers' method: `auth.importBotAuthorization`'s lifecycle
    /// side-work (DC migration on 303, caching the self user into the
    /// session with `is_self`, seeding the update state) is the whole point
    /// of `bot_sign_in` — the wire reply (`auth.Authorization`) carries
    /// nothing beyond the user it already hands back.
    async fn sign_in_bot(&self, token: String) -> PyResult<Option<String>> {
        let api_hash = self.api_hash.clone();
        self.run(move |ctx| async move {
            let client = &ctx.client;
            if client
                .is_authorized()
                .await
                .map_err(|e| invocation_payload(&e))?
            {
                return Ok(None);
            }
            let user = client
                .bot_sign_in(&token, &api_hash)
                .await
                .map_err(|e| invocation_payload(&e))?;
            ctx.ingest_peers(&[Peer::User(user.clone())]).await;
            Ok(Some(user_json(&user).to_string()))
        })
        .await
    }
}
