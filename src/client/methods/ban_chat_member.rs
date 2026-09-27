//! `PyClient::ban_chat_member` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Ban (and kick) a member. `until_date` is a unix timestamp, if any.
    ///
    /// Raw `channels.editBanned` / `messages.deleteChatUser` via
    /// `edit_banned_raw` — same wire calls as grammers' builder, with the
    /// reply's peers kept.
    #[pyo3(signature = (chat_id, user_id, until_date = None))]
    async fn ban_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        until_date: Option<i32>,
    ) -> PyResult<()> {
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

                let mut rights = all_allowed_banned_rights();
                rights.view_messages = true;
                rights.send_messages = true;
                rights.send_media = true;
                rights.send_stickers = true;
                rights.send_gifs = true;
                rights.send_games = true;
                rights.send_inline = true;
                rights.embed_links = true;
                rights.send_polls = true;
                rights.until_date = until_date.unwrap_or(0);

                edit_banned_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
            .await
            .map_err(native_task_panic)?;

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }
}
