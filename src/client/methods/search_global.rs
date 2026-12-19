use super::*;

#[pymethods]
impl PyClient {
    /// One page of a search across every chat as `{"count", "messages"}`
    /// JSON, newest first. The next page starts after the previous page's
    /// last message: its date (`offset_date`), chat and id.
    #[pyo3(signature = (query = String::new(), filter = String::from("empty"), offset_date = 0, offset_chat_id = None, offset_id = 0, limit = 100))]
    async fn search_global(
        &self,
        query: String,
        filter: String,
        offset_date: i32,
        offset_chat_id: Option<i64>,
        offset_id: i32,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let filter = messages_filter(&filter)?;
            let offset_peer = match offset_chat_id {
                Some(chat_id) => ctx.peer_ref(chat_id).await?.into(),
                None => tl::enums::InputPeer::Empty,
            };
            let res = ctx
                .invoke(&tl::functions::messages::SearchGlobal {
                    broadcasts_only: false,
                    groups_only: false,
                    users_only: false,
                    folder_id: None,
                    community: None,
                    q: query,
                    filter,
                    min_date: 0,
                    max_date: 0,
                    offset_rate: offset_date,
                    offset_peer,
                    offset_id,
                    limit,
                })
                .await?;
            let (_, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            Ok(messages_page_json(&res).to_string())
        })
        .await
    }
}
