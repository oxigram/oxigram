use super::*;

#[pymethods]
impl PyClient {
    /// Delete every message a user sent in a supergroup. True when
    /// anything was deleted.
    #[pyo3(signature = (chat_id, user_id))]
    async fn delete_user_history(&self, chat_id: i64, user_id: i64) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.channel_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let tl::enums::messages::AffectedHistory::History(affected) = ctx
                .invoke(&tl::functions::channels::DeleteParticipantHistory {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                })
                .await?;
            Ok(affected.pts_count > 0)
        })
        .await
    }
}
