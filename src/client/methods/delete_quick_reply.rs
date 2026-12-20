use super::*;

#[pymethods]
impl PyClient {
    /// Delete the quick reply `shortcut_id` with its messages
    /// (`messages.deleteQuickReplyShortcut`).
    async fn delete_quick_reply(&self, shortcut_id: i32) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::DeleteQuickReplyShortcut { shortcut_id })
                .await
        })
        .await
    }
}
