use super::*;

#[pymethods]
impl PyClient {
    /// The fact checks of messages `message_ids`, as a list of schema
    /// `fact_check` (`null` for a message without one) in the same order
    /// (`messages.getFactCheck`).
    async fn get_fact_checks(&self, chat_id: i64, message_ids: Vec<i32>) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let checks = ctx
                .invoke(&tl::functions::messages::GetFactCheck {
                    peer: peer.into(),
                    msg_id: message_ids,
                })
                .await?;
            Ok(Value::from(checks.iter().map(fact_check_json).collect::<Vec<_>>()).into())
        })
        .await
    }
}
