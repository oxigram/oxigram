use super::*;

#[pymethods]
impl PyClient {
    /// One invite link of a chat as `chat_invite_link`.
    #[pyo3(signature = (chat_id, invite_link))]
    async fn get_chat_invite_link(&self, chat_id: i64, invite_link: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::messages::GetExportedChatInvite {
                    peer: peer_ref.into(),
                    link: invite_link,
                })
                .await?;
            let users = match &reply {
                tl::enums::messages::ExportedChatInvite::Invite(reply) => &reply.users,
                tl::enums::messages::ExportedChatInvite::Replaced(reply) => &reply.users,
            };
            ctx.ingest_wire(users.clone(), Vec::new()).await;
            exported_invite_json(&reply)
                .map(Schema)
                .ok_or_else(|| err_payload("other", "Telegram answered with no invite link"))
        })
        .await
    }
}
