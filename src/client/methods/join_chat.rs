use super::*;

#[pymethods]
impl PyClient {
    /// Join a public supergroup or channel by id, or any chat by the hash of
    /// an invite link. Returns the chat as `chat`.
    #[pyo3(signature = (chat_id = None, invite_hash = None))]
    async fn join_chat(
        &self,
        chat_id: Option<i64>,
        invite_hash: Option<String>,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let result = match (chat_id, invite_hash) {
                (_, Some(hash)) => {
                    ctx.invoke(&tl::functions::messages::ImportChatInvite { hash })
                        .await?
                }
                (Some(chat_id), None) => {
                    let peer_ref = ctx.channel_ref(chat_id).await?;
                    ctx.invoke(&tl::functions::channels::JoinChannel {
                        for_news: false,
                        channel: peer_ref.into(),
                    })
                    .await?
                }
                (None, None) => return Err(err_payload("config", "join_chat needs a chat")),
            };
            match result {
                tl::enums::messages::ChatInviteJoinResult::Ok(ok) => {
                    Ok(ctx.updates_chat_json(&ok.updates).await?.into())
                }
                tl::enums::messages::ChatInviteJoinResult::WebView(_) => Err(err_payload(
                    "other",
                    "joining this chat needs a web view (a paid subscription)",
                )),
            }
        })
        .await
    }
}
