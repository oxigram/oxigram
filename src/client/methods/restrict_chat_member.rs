use super::*;

#[pymethods]
impl PyClient {
    /// Restrict a member. `permissions` is a pyrogram `ChatPermissions`
    /// object (true == allowed). Returns the chat as `chat`.
    #[pyo3(signature = (chat_id, user_id, permissions: "dict[str, Any]", until_date = None))]
    async fn restrict_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        permissions: Arg<Permissions>,
        until_date: Option<i32>,
    ) -> PyResult<Schema> {
        let Arg(permissions) = permissions;
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let rights = tl::types::ChatBannedRights {
                until_date: until_date.unwrap_or(0),
                ..banned_rights_from_permissions(&permissions)
            };
            let updates = edit_banned_raw(&ctx, chat_ref, user_ref, rights).await?;
            Ok(ctx.updates_chat_json(&updates).await?.into())
        })
        .await
    }
}
