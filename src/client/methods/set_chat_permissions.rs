use super::*;

#[pymethods]
impl PyClient {
    /// Set the default member permissions of a group (`permissions_json` is
    /// a pyrogram `ChatPermissions` object). Returns the chat as `chat` JSON.
    #[pyo3(signature = (chat_id, permissions_json))]
    async fn set_chat_permissions(
        &self,
        chat_id: i64,
        permissions_json: String,
    ) -> PyResult<String> {
        let permissions: Value = serde_json::from_str(&permissions_json)
            .map_err(|e| config_err(format!("invalid chat permissions: {e}")))?;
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
            Ok(ctx.updates_chat_json(&updates).await?.to_string())
        })
        .await
    }
}
