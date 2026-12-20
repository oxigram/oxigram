use super::*;

#[pymethods]
impl PyClient {
    /// Delete messages of one of a business account's chats on its behalf
    /// (`messages.deleteMessages` through the connection, for everyone).
    #[pyo3(signature = (business_connection_id, message_ids))]
    async fn delete_business_messages(
        &self,
        business_connection_id: String,
        message_ids: Vec<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke_as(
                Some(&business_connection_id),
                tl::functions::messages::DeleteMessages {
                    revoke: true,
                    id: message_ids,
                },
            )
            .await?;
            Ok(true)
        })
        .await
    }
}
