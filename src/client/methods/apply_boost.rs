use super::*;

#[pymethods]
impl PyClient {
    /// Boost a chat from the account's boost `slots` (every free slot when
    /// none, `premium.applyBoost`); the account's boost slots afterwards,
    /// as a list of schema `my_boost`.
    #[pyo3(signature = (chat_id, slots = None))]
    async fn apply_boost(&self, chat_id: i64, slots: Option<Vec<i32>>) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let boosts = ctx
                .invoke(&tl::functions::premium::ApplyBoost {
                    slots,
                    peer: peer.into(),
                })
                .await?;
            let tl::enums::premium::MyBoosts::Boosts(reply) = &boosts;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(my_boosts_json(&boosts).into())
        })
        .await
    }
}
