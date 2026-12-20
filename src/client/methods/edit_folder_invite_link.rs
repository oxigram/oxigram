use super::*;

#[pymethods]
impl PyClient {
    /// Rename the folder link `slug` of the folder `folder_id` or change
    /// the chats it adds (only what is given changes), as schema
    /// `folder_invite_link` (`chatlists.editExportedInvite`).
    #[pyo3(signature = (folder_id, slug, chat_ids = None, name = None))]
    async fn edit_folder_invite_link(
        &self,
        folder_id: i32,
        slug: String,
        chat_ids: Option<Vec<i64>>,
        name: Option<String>,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peers = match chat_ids {
                Some(chat_ids) => Some(ctx.input_peers(&chat_ids).await?),
                None => None,
            };
            let invite = ctx
                .invoke(&tl::functions::chatlists::EditExportedInvite {
                    chatlist: tl::enums::InputChatlist::DialogFilter(
                        tl::types::InputChatlistDialogFilter {
                            filter_id: folder_id,
                        },
                    ),
                    slug,
                    title: name,
                    peers,
                })
                .await?;
            Ok(folder_invite_link_json(&invite, &|peer| ctx.chat_json_of(peer, &[], &[])).into())
        })
        .await
    }
}
