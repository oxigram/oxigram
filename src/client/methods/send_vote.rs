use super::*;

#[pymethods]
impl PyClient {
    /// Vote in a poll with the given options' data (none retracts the
    /// vote). Returns the updated poll as `poll` JSON, or `None` when the
    /// reply carries no poll.
    #[pyo3(signature = (chat_id, message_id, options))]
    async fn send_vote(
        &self,
        chat_id: i64,
        message_id: i32,
        options: Vec<Vec<u8>>,
    ) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let updates = ctx
                .invoke_updates(&tl::functions::messages::SendVote {
                    peer: peer_ref.into(),
                    msg_id: message_id,
                    options,
                })
                .await?;
            Ok(updates_poll_json(&updates).map(|poll| poll.to_string()))
        })
        .await
    }
}
