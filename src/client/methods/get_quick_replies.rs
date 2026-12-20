use super::*;

#[pymethods]
impl PyClient {
    /// The account's quick replies as a list of schema
    /// `quick_reply_shortcut` (`messages.getQuickReplies`).
    async fn get_quick_replies(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::messages::GetQuickReplies { hash: 0 })
                .await?;
            if let tl::enums::messages::QuickReplies::Replies(replies) = &reply {
                ctx.ingest_wire(replies.users.clone(), replies.chats.clone())
                    .await;
            }
            Ok(quick_replies_json(&reply).into())
        })
        .await
    }
}
