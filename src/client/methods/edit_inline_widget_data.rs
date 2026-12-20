use super::*;

#[pymethods]
impl PyClient {
    /// Replace the public data and/or the per-message data of the widget in
    /// a message sent through inline mode, on the DC its id names
    /// (`messages.editInlineBotMessageWidgetData`); `None` keeps one, an
    /// empty string removes it.
    #[pyo3(signature = (inline_message_id, public_data = None, chat_data = None))]
    async fn edit_inline_widget_data(
        &self,
        inline_message_id: String,
        public_data: Option<String>,
        chat_data: Option<String>,
    ) -> PyResult<bool> {
        let id = unpack_inline_message_id(&inline_message_id).ok_or_else(|| {
            config_err(format!("invalid inline_message_id {inline_message_id:?}"))
        })?;
        let dc_id = match &id {
            tl::enums::InputBotInlineMessageId::Id(id) => id.dc_id,
            tl::enums::InputBotInlineMessageId::Id64(id) => id.dc_id,
        };
        self.run(move |ctx| async move {
            ctx.client
                .invoke_in_dc(
                    dc_id,
                    &tl::functions::messages::EditInlineBotMessageWidgetData {
                        id,
                        public_data,
                        chat_data,
                    },
                )
                .await
                .map_err(|e| invocation_payload(&e))
        })
        .await
    }
}
