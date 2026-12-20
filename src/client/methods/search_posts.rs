use super::*;

#[pymethods]
impl PyClient {
    /// One page of public channel posts with `hashtag` or matching `query`
    /// as `{"count", "messages", "next_rate"}`, newest first
    /// (`channels.searchPosts`). The next page starts at the previous
    /// page's `next_rate`, after its last message's chat and id.
    #[pyo3(signature = (hashtag = None, query = None, offset_rate = 0, offset_chat_id = None, offset_id = 0, limit = 100))]
    async fn search_posts(
        &self,
        hashtag: Option<String>,
        query: Option<String>,
        offset_rate: i32,
        offset_chat_id: Option<i64>,
        offset_id: i32,
        limit: i32,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let offset_peer = match offset_chat_id {
                Some(chat_id) => ctx.peer_ref(chat_id).await?.into(),
                None => tl::enums::InputPeer::Empty,
            };
            let res = ctx
                .invoke(&tl::functions::channels::SearchPosts {
                    hashtag,
                    query,
                    offset_rate,
                    offset_peer,
                    offset_id,
                    limit,
                    allow_paid_stars: None,
                })
                .await?;
            let (_, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            let mut page = messages_page_json(&res);
            page["next_rate"] = match &res {
                tl::enums::messages::Messages::Slice(m) => json!(m.next_rate),
                _ => Value::Null,
            };
            Ok(page.into())
        })
        .await
    }
}
