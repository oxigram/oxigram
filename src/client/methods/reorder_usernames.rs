use super::*;

#[pymethods]
impl PyClient {
    /// Put the active usernames of the account, or of the channel or
    /// supergroup `chat_id`, in `order` (`account.reorderUsernames`,
    /// `channels.reorderUsernames`).
    #[pyo3(signature = (order, chat_id = None))]
    async fn reorder_usernames(&self, order: Vec<String>, chat_id: Option<i64>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            match chat_id {
                Some(chat_id) => {
                    let channel = ctx.channel_ref(chat_id).await?;
                    ctx.invoke(&tl::functions::channels::ReorderUsernames {
                        channel: channel.into(),
                        order,
                    })
                    .await
                }
                None => {
                    ctx.invoke(&tl::functions::account::ReorderUsernames { order })
                        .await
                }
            }
        })
        .await
    }
}
