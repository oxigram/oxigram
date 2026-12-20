use super::*;

#[pymethods]
impl PyClient {
    /// The account's folders as schema `folders` (`messages.getDialogFilters`),
    /// their chats looked up with `messages.getPeerDialogs`.
    async fn get_folders(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let filters = ctx
                .invoke(&tl::functions::messages::GetDialogFilters {})
                .await?;
            let (users, chats) = ctx.peer_dialog_lists(folder_input_peers(&filters)).await;
            Ok(folders_json(&filters, &users, &chats).into())
        })
        .await
    }
}
