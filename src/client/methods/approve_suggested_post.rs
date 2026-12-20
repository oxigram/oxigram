use super::*;

#[pymethods]
impl PyClient {
    /// Approve a suggested post in a channel's direct messages chat, to be
    /// published at `send_date` (unix time), or at once without one.
    #[pyo3(signature = (chat_id, message_id, send_date = None))]
    async fn approve_suggested_post(
        &self,
        chat_id: i64,
        message_id: i32,
        send_date: Option<i32>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::ToggleSuggestedPostApproval {
                reject: false,
                peer: peer_ref.into(),
                msg_id: message_id,
                schedule_date: send_date,
                reject_comment: None,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
