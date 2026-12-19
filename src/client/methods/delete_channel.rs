use super::*;

#[pymethods]
impl PyClient {
    /// Delete a channel or supergroup the account owns.
    #[pyo3(signature = (chat_id))]
    async fn delete_channel(&self, chat_id: i64) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.channel_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::channels::DeleteChannel {
                channel: peer_ref.into(),
            })
            .await?;
            Ok(())
        })
        .await
    }
}
