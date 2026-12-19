use super::*;

#[pymethods]
impl PyClient {
    /// Approve or decline one user's request to join a chat.
    #[pyo3(signature = (chat_id, user_id, approved))]
    async fn hide_chat_join_request(
        &self,
        chat_id: i64,
        user_id: i64,
        approved: bool,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            ctx.invoke_updates(&tl::functions::messages::HideChatJoinRequest {
                approved,
                peer: peer_ref.into(),
                user_id: user_ref.into(),
            })
            .await?;
            Ok(())
        })
        .await
    }
}
