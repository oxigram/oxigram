use super::*;

#[pymethods]
impl PyClient {
    /// A page of up to `limit` of a chat's boosts from `offset` (empty for
    /// the first page), only the ones from gift codes with `gifts`, as
    /// schema `boosts_page` (`premium.getBoostsList`).
    #[pyo3(signature = (chat_id, offset, limit, gifts = false))]
    async fn get_boosts(
        &self,
        chat_id: i64,
        offset: String,
        limit: i32,
        gifts: bool,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let list = ctx
                .invoke(&tl::functions::premium::GetBoostsList {
                    gifts,
                    peer: peer.into(),
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::premium::BoostsList::List(reply) = &list;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            Ok(boosts_page_json(&list).into())
        })
        .await
    }
}
