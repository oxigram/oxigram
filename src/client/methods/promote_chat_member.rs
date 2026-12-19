//! `PyClient::promote_chat_member` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Promote or demote a member. `privileges_json` is a pyrogram
    /// `ChatPrivileges` object (all false == demote).
    ///
    /// Raw `channels.editAdmin` / `messages.editChatAdmin` via
    /// `edit_admin_raw` — same wire calls as grammers' builder, with the
    /// reply's peers kept.
    #[pyo3(signature = (chat_id, user_id, privileges_json))]
    async fn promote_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        privileges_json: String,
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

                let privileges: Value = serde_json::from_str(&privileges_json)
                    .map_err(|e| err_payload("config", format!("invalid chat privileges: {e}")))?;
                let enabled = |key: &str| {
                    privileges
                        .get(key)
                        .and_then(Value::as_bool)
                        .unwrap_or(false)
                };

                let rights = tl::types::ChatAdminRights {
                    change_info: enabled("can_change_info"),
                    post_messages: enabled("can_post_messages"),
                    edit_messages: enabled("can_edit_messages"),
                    delete_messages: enabled("can_delete_messages"),
                    ban_users: enabled("can_restrict_members"),
                    invite_users: enabled("can_invite_users"),
                    pin_messages: enabled("can_pin_messages"),
                    add_admins: enabled("can_promote_members"),
                    anonymous: enabled("is_anonymous"),
                    manage_call: enabled("can_manage_video_chats"),
                    other: enabled("can_manage_chat"),
                    manage_topics: false,
                    post_stories: false,
                    edit_stories: false,
                    delete_stories: false,
                    manage_direct_messages: false,
                    manage_ranks: false,
                };

                edit_admin_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
            .await
            .map_err(native_task_panic)?;

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }
}
