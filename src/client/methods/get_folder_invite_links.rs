use super::*;

#[pymethods]
impl PyClient {
    /// The shareable links of the folder `folder_id`, as a list of schema
    /// `folder_invite_link` (`chatlists.getExportedInvites`).
    async fn get_folder_invite_links(&self, folder_id: i32) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let tl::enums::chatlists::ExportedInvites::Invites(reply) = ctx
                .invoke(&tl::functions::chatlists::GetExportedInvites {
                    chatlist: tl::enums::InputChatlist::DialogFilter(
                        tl::types::InputChatlistDialogFilter {
                            filter_id: folder_id,
                        },
                    ),
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            let chat = |peer: &tl::enums::Peer| ctx.chat_json_of(peer, &reply.users, &reply.chats);
            let links: Vec<Value> = reply
                .invites
                .iter()
                .map(|invite| folder_invite_link_json(invite, &chat))
                .collect();
            Ok(Value::from(links).into())
        })
        .await
    }
}
