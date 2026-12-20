use super::*;

#[pymethods]
impl PyClient {
    /// Delete the folder link `slug` of the folder `folder_id`
    /// (`chatlists.deleteExportedInvite`).
    async fn delete_folder_invite_link(&self, folder_id: i32, slug: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::chatlists::DeleteExportedInvite {
                chatlist: tl::enums::InputChatlist::DialogFilter(
                    tl::types::InputChatlistDialogFilter {
                        filter_id: folder_id,
                    },
                ),
                slug,
            })
            .await
        })
        .await
    }
}
