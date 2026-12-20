use super::*;

#[pymethods]
impl PyClient {
    /// When the other side of a private chat read the account's message
    /// `message_id`, as a unix time (`messages.getOutboxReadDate`).
    async fn get_message_read_date(&self, chat_id: i64, message_id: i32) -> PyResult<i32> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let tl::enums::OutboxReadDate::Date(read) = ctx
                .invoke(&tl::functions::messages::GetOutboxReadDate {
                    peer: peer.into(),
                    msg_id: message_id,
                })
                .await?;
            Ok(read.date)
        })
        .await
    }
}
