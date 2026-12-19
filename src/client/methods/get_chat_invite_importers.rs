use super::*;

#[pymethods]
impl PyClient {
    /// One page of the users who joined a chat (by `invite_link`, or by any
    /// link), or with `requested` who asked to join, as
    /// `{"count", "joiners"}` JSON. The next page starts after the previous
    /// page's last joiner (their join date and user id).
    #[pyo3(signature = (chat_id, invite_link = None, requested = false, query = None, limit = 100, offset_date = 0, offset_user = None))]
    #[allow(clippy::too_many_arguments)]
    async fn get_chat_invite_importers(
        &self,
        chat_id: i64,
        invite_link: Option<String>,
        requested: bool,
        query: Option<String>,
        limit: i32,
        offset_date: i32,
        offset_user: Option<i64>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let offset_user = match offset_user {
                Some(user_id) => ctx.peer_ref(user_id).await?.into(),
                None => tl::enums::InputUser::Empty,
            };
            let tl::enums::messages::ChatInviteImporters::Importers(reply) = ctx
                .invoke(&tl::functions::messages::GetChatInviteImporters {
                    requested,
                    subscription_expired: false,
                    peer: peer_ref.into(),
                    link: invite_link,
                    q: query,
                    offset_date,
                    offset_user,
                    limit,
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            let joiners: Vec<Value> = reply
                .importers
                .iter()
                .map(|importer| chat_joiner_json(importer, &reply.users))
                .collect();
            Ok(json!({"count": reply.count, "joiners": joiners}).to_string())
        })
        .await
    }
}
