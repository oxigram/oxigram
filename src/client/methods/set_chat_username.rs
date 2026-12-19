use super::*;

#[pymethods]
impl PyClient {
    /// Set (or, with an empty string, remove) the public username of a
    /// supergroup or channel; users and basic groups raise `ValueError`.
    #[pyo3(signature = (chat_id, username))]
    async fn set_chat_username(&self, chat_id: i64, username: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.channel_ref(chat_id).await?;
            ctx.invoke(&tl::functions::channels::UpdateUsername {
                channel: peer_ref.into(),
                username,
            })
            .await
        })
        .await
    }
}
