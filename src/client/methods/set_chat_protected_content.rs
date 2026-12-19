use super::*;

#[pymethods]
impl PyClient {
    /// Turn forwarding and saving protection of a chat's content on or off.
    #[pyo3(signature = (chat_id, enabled))]
    async fn set_chat_protected_content(&self, chat_id: i64, enabled: bool) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::ToggleNoForwards {
                peer: peer_ref.into(),
                enabled,
                request_msg_id: None,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
