use super::*;

#[pymethods]
impl PyClient {
    /// Set a supergroup's slow-mode delay in seconds (0 turns it off).
    #[pyo3(signature = (chat_id, seconds))]
    async fn set_slow_mode(&self, chat_id: i64, seconds: i32) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.channel_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::channels::ToggleSlowMode {
                channel: peer_ref.into(),
                seconds,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
