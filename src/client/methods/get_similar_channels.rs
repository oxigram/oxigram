use super::*;

#[pymethods]
impl PyClient {
    /// Channels like `chat_id`, or like the channels the account joined
    /// when none (`channels.getChannelRecommendations`), as a list of
    /// schema chats.
    #[pyo3(signature = (chat_id = None))]
    async fn get_similar_channels(&self, chat_id: Option<i64>) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let channel = match chat_id {
                Some(chat_id) => Some(ctx.peer_ref(chat_id).await?.into()),
                None => None,
            };
            let chats = match ctx
                .invoke(&tl::functions::channels::GetChannelRecommendations { channel })
                .await?
            {
                tl::enums::messages::Chats::Chats(c) => c.chats,
                tl::enums::messages::Chats::Slice(c) => c.chats,
            };
            let peers = ctx.ingest_wire(Vec::new(), chats).await;
            Ok(Value::from(peers.iter().map(peer_json).collect::<Vec<_>>()).into())
        })
        .await
    }
}
