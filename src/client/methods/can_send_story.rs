use super::*;

#[pymethods]
impl PyClient {
    /// How many more stories the account may post in a chat now; a chat
    /// it cannot post in raises the reason.
    #[pyo3(signature = (chat_id))]
    async fn can_send_story(&self, chat_id: i64) -> PyResult<i32> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::stories::CanSendStoryCount::Count(count) = ctx
                .invoke(&tl::functions::stories::CanSendStory {
                    peer: peer_ref.into(),
                })
                .await?;
            Ok(count.count_remains)
        })
        .await
    }
}
