use super::*;

#[pymethods]
impl PyClient {
    /// Add the folder of the link `slug` with the chats `chat_ids`, joining
    /// them (`chatlists.joinChatlistInvite`).
    async fn join_folder(&self, slug: String, chat_ids: Vec<i64>) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peers = ctx.input_peers(&chat_ids).await?;
            ctx.invoke_updates(&tl::functions::chatlists::JoinChatlistInvite { slug, peers })
                .await?;
            Ok(())
        })
        .await
    }
}
