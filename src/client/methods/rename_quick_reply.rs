use super::*;

#[pymethods]
impl PyClient {
    /// Rename the quick reply `shortcut_id` to `name`
    /// (`messages.editQuickReplyShortcut`).
    async fn rename_quick_reply(&self, shortcut_id: i32, name: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::EditQuickReplyShortcut {
                shortcut_id,
                shortcut: name,
            })
            .await
        })
        .await
    }
}
