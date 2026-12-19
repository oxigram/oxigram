use super::*;

#[pymethods]
impl PyClient {
    /// One page of a chat's search results as `{"count", "messages"}`
    /// JSON, newest first; `filter` is a `MessagesFilter` value and
    /// `from_user` limits the results to one sender.
    #[pyo3(signature = (chat_id, query = String::new(), filter = String::from("empty"), offset = 0, limit = 100, from_user = None))]
    #[allow(clippy::too_many_arguments)]
    async fn search_messages(
        &self,
        chat_id: i64,
        query: String,
        filter: String,
        offset: i32,
        limit: i32,
        from_user: Option<i64>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let filter = messages_filter(&filter)?;
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let from_id = match from_user {
                Some(user_id) => Some(ctx.peer_ref(user_id).await?.into()),
                None => None,
            };
            let res = ctx
                .invoke(&tl::functions::messages::Search {
                    peer: peer_ref.into(),
                    q: query,
                    from_id,
                    saved_peer_id: None,
                    saved_reaction: None,
                    top_msg_id: None,
                    filter,
                    min_date: 0,
                    max_date: 0,
                    offset_id: 0,
                    add_offset: offset,
                    limit,
                    max_id: 0,
                    min_id: 0,
                    hash: 0,
                })
                .await?;
            let (_, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            Ok(messages_page_json(&res).to_string())
        })
        .await
    }
}
