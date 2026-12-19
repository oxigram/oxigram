use super::*;

#[pymethods]
impl PyClient {
    /// Delete a forum topic with all its messages. Telegram deletes a
    /// large topic in batches, so the request repeats until nothing is
    /// left.
    #[pyo3(signature = (chat_id, topic_id))]
    async fn delete_forum_topic(&self, chat_id: i64, topic_id: i32) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            loop {
                let tl::enums::messages::AffectedHistory::History(affected) = ctx
                    .invoke(&tl::functions::messages::DeleteTopicHistory {
                        peer: peer_ref.into(),
                        top_msg_id: topic_id,
                    })
                    .await?;
                if affected.offset <= 0 {
                    return Ok(());
                }
            }
        })
        .await
    }
}
