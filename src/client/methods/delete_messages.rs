use super::*;

#[pymethods]
impl PyClient {
    /// Delete messages; returns the number actually deleted. `revoke`
    /// deletes them for everyone in private chats and basic groups;
    /// channel and supergroup deletions always are. `business_connection_id`
    /// deletes from a business account's chat.
    #[pyo3(signature = (chat_id, message_ids, revoke = true, business_connection_id = None))]
    async fn delete_messages(
        &self,
        chat_id: i64,
        message_ids: Vec<i32>,
        revoke: bool,
        business_connection_id: Option<String>,
    ) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            // The number deleted is the `pts_count` of `affectedMessages`.
            // A business account's chats are private: its deletes are
            // `messages.deleteMessages`, sent through the connection.
            let affected = if let Some(connection_id) = business_connection_id {
                let request = tl::functions::messages::DeleteMessages {
                    revoke,
                    id: message_ids,
                };
                ctx.client
                    .invoke(&tl::functions::InvokeWithBusinessConnection {
                        connection_id,
                        query: request,
                    })
                    .await
            } else if peer_ref.id.kind() == PeerKind::Channel {
                ctx.client
                    .invoke(&tl::functions::channels::DeleteMessages {
                        channel: peer_ref.into(),
                        id: message_ids,
                    })
                    .await
            } else {
                ctx.client
                    .invoke(&tl::functions::messages::DeleteMessages {
                        revoke,
                        id: message_ids,
                    })
                    .await
            }
            .map_err(|e| invocation_payload(&e))?;

            let tl::enums::messages::AffectedMessages::Messages(affected) = affected;
            Ok(affected.pts_count as usize)
        })
        .await
    }
}
