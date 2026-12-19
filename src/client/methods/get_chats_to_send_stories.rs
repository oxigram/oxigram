use super::*;

#[pymethods]
impl PyClient {
    /// The channels the account may post stories in, as a JSON array of
    /// `chat`.
    async fn get_chats_to_send_stories(&self) -> PyResult<String> {
        self.run(move |ctx| async move {
            let chats = match ctx
                .invoke(&tl::functions::stories::GetChatsToSend {})
                .await?
            {
                tl::enums::messages::Chats::Chats(c) => c.chats,
                tl::enums::messages::Chats::Slice(c) => c.chats,
            };
            let peers = ctx.ingest_wire(Vec::new(), chats).await;
            Ok(Value::from(peers.iter().map(peer_json).collect::<Vec<_>>()).to_string())
        })
        .await
    }
}
