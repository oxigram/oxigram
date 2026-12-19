use super::*;

#[pymethods]
impl PyClient {
    /// Delete a revoked invite link of a chat.
    #[pyo3(signature = (chat_id, invite_link))]
    async fn delete_chat_invite_link(&self, chat_id: i64, invite_link: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::messages::DeleteExportedChatInvite {
                peer: peer_ref.into(),
                link: invite_link,
            })
            .await
        })
        .await
    }
}
