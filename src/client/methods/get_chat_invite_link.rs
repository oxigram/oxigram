use super::*;

#[pymethods]
impl PyClient {
    /// One invite link of a chat as `chat_invite_link` JSON.
    #[pyo3(signature = (chat_id, invite_link))]
    async fn get_chat_invite_link(&self, chat_id: i64, invite_link: String) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::messages::GetExportedChatInvite {
                    peer: peer_ref.into(),
                    link: invite_link,
                })
                .await?;
            exported_invite_json(&reply)
                .map(|link| link.to_string())
                .ok_or_else(|| err_payload("other", "Telegram answered with no invite link"))
        })
        .await
    }
}
