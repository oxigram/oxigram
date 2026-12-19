use super::*;

#[pymethods]
impl PyClient {
    /// Set the description of a group or channel; a user raises
    /// `ValueError`.
    #[pyo3(signature = (chat_id, description))]
    async fn set_chat_description(&self, chat_id: i64, description: String) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.group_ref(chat_id).await?;
            ctx.invoke(&tl::functions::messages::EditChatAbout {
                peer: peer_ref.into(),
                about: description,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
