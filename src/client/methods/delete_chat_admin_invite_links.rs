use super::*;

#[pymethods]
impl PyClient {
    /// Delete every revoked invite link an admin made in a chat.
    #[pyo3(signature = (chat_id, admin_id))]
    async fn delete_chat_admin_invite_links(&self, chat_id: i64, admin_id: i64) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let admin_ref = ctx.peer_ref(admin_id).await?;
            ctx.invoke(&tl::functions::messages::DeleteRevokedExportedChatInvites {
                peer: peer_ref.into(),
                admin_id: admin_ref.into(),
            })
            .await
        })
        .await
    }
}
