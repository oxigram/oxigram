use super::*;

#[pymethods]
impl PyClient {
    /// Remove the folder `folder_id`, added from a link, and leave the
    /// chats `chat_ids` (`chatlists.leaveChatlist`).
    async fn leave_folder(&self, folder_id: i32, chat_ids: Vec<i64>) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peers = ctx.input_peers(&chat_ids).await?;
            ctx.invoke_updates(&tl::functions::chatlists::LeaveChatlist {
                chatlist: tl::enums::InputChatlist::DialogFilter(
                    tl::types::InputChatlistDialogFilter {
                        filter_id: folder_id,
                    },
                ),
                peers,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
