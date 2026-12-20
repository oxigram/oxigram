use super::*;

#[pymethods]
impl PyClient {
    /// A new shareable link of the folder `folder_id` that adds `chat_ids`,
    /// named `name`, as schema `folder_invite_link`
    /// (`chatlists.exportChatlistInvite`).
    #[pyo3(signature = (folder_id, chat_ids, name = String::new()))]
    async fn create_folder_invite_link(
        &self,
        folder_id: i32,
        chat_ids: Vec<i64>,
        name: String,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peers = ctx.input_peers(&chat_ids).await?;
            let tl::enums::chatlists::ExportedChatlistInvite::Invite(reply) = ctx
                .invoke(&tl::functions::chatlists::ExportChatlistInvite {
                    chatlist: tl::enums::InputChatlist::DialogFilter(
                        tl::types::InputChatlistDialogFilter {
                            filter_id: folder_id,
                        },
                    ),
                    title: name,
                    peers,
                })
                .await?;
            Ok(
                folder_invite_link_json(&reply.invite, &|peer| ctx.chat_json_of(peer, &[], &[]))
                    .into(),
            )
        })
        .await
    }
}
