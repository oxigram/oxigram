use super::*;

#[pymethods]
impl PyClient {
    /// How many members of a chat are online.
    #[pyo3(signature = (chat_id))]
    async fn get_chat_online_count(&self, chat_id: i64) -> PyResult<i32> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::ChatOnlines::Onlines(onlines) = ctx
                .invoke(&tl::functions::messages::GetOnlines {
                    peer: peer_ref.into(),
                })
                .await?;
            Ok(onlines.onlines)
        })
        .await
    }
}
