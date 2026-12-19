use super::*;

#[pymethods]
impl PyClient {
    /// The stories a chat has up right now, as `{"max_read_id",
    /// "stories"}` JSON (`stories` of schema `story`).
    #[pyo3(signature = (chat_id))]
    async fn get_peer_stories(&self, chat_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::stories::GetPeerStories {
                    peer: peer_ref.into(),
                })
                .await?;
            let tl::enums::stories::PeerStories::Stories(stories) = &reply;
            ctx.ingest_wire(stories.users.clone(), stories.chats.clone())
                .await;
            Ok(peer_stories_json(&reply).to_string())
        })
        .await
    }
}
