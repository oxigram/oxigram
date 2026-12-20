use super::*;

#[pymethods]
impl PyClient {
    /// What the folder link `slug` adds, as schema `folder_invite`
    /// (`chatlists.checkChatlistInvite`).
    async fn check_folder_invite_link(&self, slug: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let invite = ctx
                .invoke(&tl::functions::chatlists::CheckChatlistInvite { slug })
                .await?;
            let (users, chats) = match &invite {
                tl::enums::chatlists::ChatlistInvite::Invite(i) => (&i.users, &i.chats),
                tl::enums::chatlists::ChatlistInvite::Already(i) => (&i.users, &i.chats),
            };
            ctx.ingest_wire(users.clone(), chats.clone()).await;
            Ok(folder_invite_json(&invite).into())
        })
        .await
    }
}
