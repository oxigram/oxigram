use super::*;

#[pymethods]
impl PyClient {
    /// Set the default member permissions of a group (`permissions` is
    /// a pyrogram `ChatPermissions` object). Returns the chat as `chat`.
    #[pyo3(signature = (chat_id, permissions: "dict[str, Any]"))]
    async fn set_chat_permissions(
        &self,
        chat_id: i64,
        permissions: Arg<Permissions>,
    ) -> PyResult<Schema> {
        let Arg(permissions) = permissions;
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let updates = ctx
                .invoke(&tl::functions::messages::EditChatDefaultBannedRights {
                    peer: peer_ref.into(),
                    banned_rights: tl::enums::ChatBannedRights::Rights(
                        banned_rights_from_permissions(&permissions),
                    ),
                })
                .await?;
            Ok(ctx.updates_chat_json(&updates).await?.into())
        })
        .await
    }
}
