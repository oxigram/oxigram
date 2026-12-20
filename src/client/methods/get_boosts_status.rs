use super::*;

#[pymethods]
impl PyClient {
    /// A chat's boost level and progress, as schema `chat_boost_status`
    /// (`premium.getBoostsStatus`).
    #[pyo3(signature = (chat_id))]
    async fn get_boosts_status(&self, chat_id: i64) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let status = ctx
                .invoke(&tl::functions::premium::GetBoostsStatus { peer: peer.into() })
                .await?;
            Ok(boosts_status_json(&status).into())
        })
        .await
    }
}
