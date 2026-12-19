use super::*;

#[pymethods]
impl PyClient {
    /// Rename a group or channel; a user raises `ValueError`.
    #[pyo3(signature = (chat_id, title))]
    async fn set_chat_title(&self, chat_id: i64, title: String) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.group_ref(chat_id).await?;
            if peer_ref.id.kind() == PeerKind::Chat {
                ctx.invoke_updates(&tl::functions::messages::EditChatTitle {
                    chat_id: peer_ref.into(),
                    title,
                })
                .await?;
            } else {
                ctx.invoke_updates(&tl::functions::channels::EditTitle {
                    channel: peer_ref.into(),
                    title,
                })
                .await?;
            }
            Ok(())
        })
        .await
    }
}
