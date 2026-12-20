use super::*;

#[pymethods]
impl PyClient {
    /// Replace the public data and/or the per-message data of the widget in
    /// a message (`messages.editMessageWidgetData`); `None` keeps one, an
    /// empty string removes it.
    #[pyo3(signature = (chat_id, message_id, public_data = None, chat_data = None))]
    async fn edit_message_widget_data(
        &self,
        chat_id: i64,
        message_id: i32,
        public_data: Option<String>,
        chat_data: Option<String>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::EditMessageWidgetData {
                peer: peer_ref.into(),
                id: message_id,
                public_data,
                chat_data,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
