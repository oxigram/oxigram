use super::*;

#[pymethods]
impl PyClient {
    /// Mark a message a business account received, and those before it, as
    /// read on the account's behalf (`messages.readHistory` through the
    /// connection).
    #[pyo3(signature = (business_connection_id, chat_id, message_id))]
    async fn read_business_message(
        &self,
        business_connection_id: String,
        chat_id: i64,
        message_id: i32,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            ctx.invoke_as(
                Some(&business_connection_id),
                tl::functions::messages::ReadHistory {
                    peer: peer.into(),
                    max_id: message_id,
                },
            )
            .await?;
            Ok(true)
        })
        .await
    }
}
