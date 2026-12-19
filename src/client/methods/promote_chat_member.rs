use super::*;

#[pymethods]
impl PyClient {
    /// Promote or demote a member. `privileges_json` is a pyrogram
    /// `ChatPrivileges` object (all false == demote).
    #[pyo3(signature = (chat_id, user_id, privileges_json))]
    async fn promote_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        privileges_json: String,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;

            let privileges: Value = serde_json::from_str(&privileges_json)
                .map_err(|e| err_payload("config", format!("invalid chat privileges: {e}")))?;
            let rights = admin_rights_from_privileges(&privileges);

            edit_admin_raw(&ctx, chat_ref, user_ref, rights).await
        })
        .await
    }
}
