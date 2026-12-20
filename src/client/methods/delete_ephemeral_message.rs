use super::*;

#[pymethods]
impl PyClient {
    /// Delete the ephemeral message `ephemeral_message_id` that
    /// `receiver_user_id` received in `chat_id` (`ephemeral.deleteMessage`).
    #[pyo3(signature = (chat_id, receiver_user_id, ephemeral_message_id))]
    async fn delete_ephemeral_message(
        &self,
        chat_id: i64,
        receiver_user_id: i64,
        ephemeral_message_id: i32,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?.into();
            let receiver_id = ctx.peer_ref(receiver_user_id).await?.into();
            ctx.invoke(&tl::functions::ephemeral::DeleteMessage {
                peer: Some(peer),
                receiver_id,
                id: ephemeral_message_id,
            })
            .await
        })
        .await
    }
}
