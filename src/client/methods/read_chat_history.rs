use super::*;

#[pymethods]
impl PyClient {
    /// Mark a chat's messages read up to `max_id` (0: all of them).
    #[pyo3(signature = (chat_id, max_id = 0))]
    async fn read_chat_history(&self, chat_id: i64, max_id: i32) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            if peer_ref.id.kind() == PeerKind::Channel {
                ctx.invoke(&tl::functions::channels::ReadHistory {
                    channel: peer_ref.into(),
                    max_id,
                })
                .await?;
            } else {
                ctx.invoke(&tl::functions::messages::ReadHistory {
                    peer: peer_ref.into(),
                    max_id,
                })
                .await?;
            }
            Ok(())
        })
        .await
    }
}
