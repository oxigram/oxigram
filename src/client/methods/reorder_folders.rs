use super::*;

#[pymethods]
impl PyClient {
    /// Put the folders in `order`, `0` standing for the "All chats" list
    /// (`messages.updateDialogFiltersOrder`).
    async fn reorder_folders(&self, order: Vec<i32>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::UpdateDialogFiltersOrder { order })
                .await
        })
        .await
    }
}
