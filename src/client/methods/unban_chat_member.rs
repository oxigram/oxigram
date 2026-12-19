use super::*;

#[pymethods]
impl PyClient {
    /// Unban a member (restore default permissions).
    #[pyo3(signature = (chat_id, user_id))]
    async fn unban_chat_member(&self, chat_id: i64, user_id: i64) -> PyResult<()> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            edit_banned_raw(&ctx, chat_ref, user_ref, all_allowed_banned_rights()).await?;
            Ok(())
        })
        .await
    }
}
