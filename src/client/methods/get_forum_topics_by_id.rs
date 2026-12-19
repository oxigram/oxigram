use super::*;

#[pymethods]
impl PyClient {
    /// Some of a forum's topics by id, as `{"count", "topics"}` JSON
    /// (`topics` of schema `forum_topic`, a deleted one with only its id).
    #[pyo3(signature = (chat_id, topic_ids))]
    async fn get_forum_topics_by_id(&self, chat_id: i64, topic_ids: Vec<i32>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let page = ctx
                .invoke(&tl::functions::messages::GetForumTopicsById {
                    peer: peer_ref.into(),
                    topics: topic_ids,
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
