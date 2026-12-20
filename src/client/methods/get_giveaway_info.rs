use super::*;

#[pymethods]
impl PyClient {
    /// What the account knows of the giveaway in message `message_id`, as
    /// schema `giveaway_info` (`payments.getGiveawayInfo`).
    async fn get_giveaway_info(&self, chat_id: i64, message_id: i32) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?.into();
            let info = ctx
                .invoke(&tl::functions::payments::GetGiveawayInfo {
                    peer,
                    msg_id: message_id,
                })
                .await?;
            Ok(giveaway_info_json(&info).into())
        })
        .await
    }
}
