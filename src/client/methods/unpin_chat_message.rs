use super::*;

#[pymethods]
impl PyClient {
    /// Unpin one message (in a business account's chat with
    /// `business_connection_id`).
    #[pyo3(signature = (chat_id, message_id = 0, business_connection_id = None))]
    async fn unpin_chat_message(
        &self,
        chat_id: i64,
        message_id: i32,
        business_connection_id: Option<String>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let request = tl::functions::messages::UpdatePinnedMessage {
                silent: false,
                peer: peer_ref.into(),
                id: message_id,
                unpin: true,
                pm_oneside: false,
            };
            let updates = ctx
                .invoke_as(business_connection_id.as_deref(), request)
                .await?;
            ctx.ingest_updates(&updates).await;
            Ok(())
        })
        .await
    }
}
