use super::*;

#[pymethods]
impl PyClient {
    /// One page of a forum's topics, most recently active first, as
    /// `{"count", "topics"}` JSON (`topics` of schema `forum_topic`). The
    /// next page starts after the previous page's last topic: its top
    /// message's date and id, and its own id.
    #[pyo3(signature = (chat_id, query = None, limit = 100, offset_date = 0, offset_id = 0, offset_topic = 0))]
    #[allow(clippy::too_many_arguments)]
    async fn get_forum_topics(
        &self,
        chat_id: i64,
        query: Option<String>,
        limit: i32,
        offset_date: i32,
        offset_id: i32,
        offset_topic: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::messages::GetForumTopics {
                    peer: peer_ref.into(),
                    q: query,
                    offset_date,
                    offset_id,
                    offset_topic,
                    limit,
                })
                .await?;
            let tl::enums::messages::ForumTopics::Topics(reply) = &page;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(forum_topics_page_json(&page).to_string())
        })
        .await
    }
}
