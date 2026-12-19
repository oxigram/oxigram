use super::*;

#[pymethods]
impl PyClient {
    /// How many profile photos a user has, or how many photo changes a
    /// group or channel had.
    #[pyo3(signature = (chat_id))]
    async fn get_chat_photos_count(&self, chat_id: i64) -> PyResult<i32> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            if peer_ref.id.kind() == PeerKind::User {
                let reply = ctx
                    .invoke(&tl::functions::photos::GetUserPhotos {
                        user_id: peer_ref.into(),
                        offset: 0,
                        max_id: 0,
                        limit: 1,
                    })
                    .await?;
                return Ok(match reply {
                    tl::enums::photos::Photos::Photos(p) => p.photos.len() as i32,
                    tl::enums::photos::Photos::Slice(p) => p.count,
                });
            }
            let counters = ctx
                .invoke(&tl::functions::messages::GetSearchCounters {
                    peer: peer_ref.into(),
                    saved_peer_id: None,
                    top_msg_id: None,
                    filters: vec![tl::enums::MessagesFilter::InputMessagesFilterChatPhotos],
                })
                .await?;
            Ok(counters
                .first()
                .map(|tl::enums::messages::SearchCounter::Counter(counter)| counter.count)
                .unwrap_or(0))
        })
        .await
    }
}
