//! `PyClient::delete_messages` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Delete messages; returns the number actually deleted. `revoke`
    /// deletes them for everyone in private chats and basic groups;
    /// channel and supergroup deletions always are.
    #[pyo3(signature = (chat_id, message_ids, revoke = true))]
    async fn delete_messages(
        &self,
        chat_id: i64,
        message_ids: Vec<i32>,
        revoke: bool,
    ) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            // The wire returns `affectedMessages` (a pts pair); the number
            // of messages actually deleted is the pts_count, exactly what
            // grammers reports back.
            let affected = if peer_ref.id.kind() == PeerKind::Channel {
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
