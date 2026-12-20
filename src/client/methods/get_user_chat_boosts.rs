use super::*;

#[pymethods]
impl PyClient {
    /// The boosts a user gave a chat, as schema `user_chat_boosts`.
    #[pyo3(signature = (chat_id, user_id))]
    async fn get_user_chat_boosts(&self, chat_id: i64, user_id: i64) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let user = ctx.peer_ref(user_id).await?;
            let list = ctx
                .invoke(&tl::functions::premium::GetUserBoosts {
                    peer: peer.into(),
                    user_id: user.into(),
                })
                .await?;
            let tl::enums::premium::BoostsList::List(reply) = &list;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            Ok(user_chat_boosts_json(&list).into())
        })
        .await
    }
}
