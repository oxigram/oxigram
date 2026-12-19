use super::*;

#[pymethods]
impl PyClient {
    /// Approve or decline every pending request to join a chat, or only
    /// those made through `invite_link`.
    #[pyo3(signature = (chat_id, approved, invite_link = None))]
    async fn hide_all_chat_join_requests(
        &self,
        chat_id: i64,
        approved: bool,
        invite_link: Option<String>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::HideAllChatJoinRequests {
                approved,
                peer: peer_ref.into(),
                link: invite_link,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
