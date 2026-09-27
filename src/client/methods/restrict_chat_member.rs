//! `PyClient::restrict_chat_member` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
    /// object (true == allowed).
    ///
    /// Raw `channels.editBanned` via `edit_banned_raw` — the flags grammers'
    /// builder sets, inverted the same way ("not allowed" == banned flag on).
    #[pyo3(signature = (chat_id, user_id, permissions_json, until_date = None))]
    async fn restrict_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        permissions_json: String,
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

                let perms: Value = serde_json::from_str(&permissions_json)
                    .map_err(|e| err_payload("config", format!("invalid chat permissions: {e}")))?;
                let allowed = |key: &str| perms.get(key).and_then(Value::as_bool).unwrap_or(false);

                let mut rights = all_allowed_banned_rights();
                if !allowed("can_send_messages") {
                    rights.send_messages = true;
                }
                if !allowed("can_send_media_messages") {
                    rights.send_media = true;
                }
                if !allowed("can_send_other_messages") {
                    rights.send_stickers = true;
                    rights.send_gifs = true;
                    rights.send_games = true;
                    rights.send_inline = true;
                }
                if !allowed("can_send_polls") {
                    rights.send_polls = true;
                }
                if !allowed("can_add_web_page_previews") {
                    rights.embed_links = true;
                }
                if !allowed("can_change_info") {
                    rights.change_info = true;
                }
                if !allowed("can_invite_users") {
                    rights.invite_users = true;
                }
                if !allowed("can_pin_messages") {
                    rights.pin_messages = true;
                }
                rights.until_date = until_date.unwrap_or(0);

                edit_banned_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
            .await
            .map_err(native_task_panic)?;

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }
}
