//! `PyClient::unban_chat_member` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Unban a member (restore default permissions).
    ///
    /// The raw all-allowed `channels.editBanned` — "everything restored by
    /// default == unban" — with the reply's peers kept.
    #[pyo3(signature = (chat_id, user_id))]
    async fn unban_chat_member(&self, chat_id: i64, user_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<PeerRefs> = handle
            .spawn(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                edit_banned_raw(
                    &client,
                    &session,
                    &peers_full,
                    chat_ref,
                    user_ref,
                    all_allowed_banned_rights(),
                )
                .await
            })
            .await
            .map_err(native_task_panic)?;

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }
}
