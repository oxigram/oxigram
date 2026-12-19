use super::*;

#[pymethods]
impl PyClient {
    /// Choose the default identity (user or channel) the account sends as
    /// in a chat.
    #[pyo3(signature = (chat_id, send_as_chat_id))]
    async fn set_send_as_chat(&self, chat_id: i64, send_as_chat_id: i64) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let send_as_ref = ctx.peer_ref(send_as_chat_id).await?;
            ctx.invoke(&tl::functions::messages::SaveDefaultSendAs {
                peer: peer_ref.into(),
                send_as: send_as_ref.into(),
            })
            .await
        })
        .await
    }
}
