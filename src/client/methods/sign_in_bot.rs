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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let api_hash = self.api_hash.clone();
        let peers_full = Arc::clone(&self.peers_full);
        let handle = runtime().handle().clone();
        let result: CoreResult<Option<(Value, PeerRefs)>> = handle
            .spawn(async move {
                if !client
                    .is_authorized()
                    .await
                    .map_err(|e| invocation_payload(&e))?
                {
                    let user = client
                        .bot_sign_in(&token, &api_hash)
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let refs =
                        ingest_peers(&session, &peers_full, &[Peer::User(user.clone())]).await;

                    Ok(Some((user_json(&user), refs)))
                } else {
                    Ok(None)
                }
            })
            .await
            .map_err(native_task_panic)?;

        match result.map_err(to_py_err)? {
            Some((me, refs)) => {
                self.cache_extend(refs);
                Ok(Some(me.to_string()))
            }
            None => Ok(None),
        }
    }
}
