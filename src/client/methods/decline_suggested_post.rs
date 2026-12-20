use super::*;

#[pymethods]
impl PyClient {
    /// Decline a suggested post in a channel's direct messages chat,
    /// telling its author why with `comment`.
    #[pyo3(signature = (chat_id, message_id, comment = None))]
    async fn decline_suggested_post(
        &self,
        chat_id: i64,
        message_id: i32,
        comment: Option<String>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::ToggleSuggestedPostApproval {
                reject: true,
                peer: peer_ref.into(),
                msg_id: message_id,
                schedule_date: None,
                reject_comment: comment,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
