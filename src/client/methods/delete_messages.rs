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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<usize> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                // The wire returns `affectedMessages` (a pts pair); the number
                // of messages actually deleted is the pts_count, exactly what
                // grammers reports back.
                let affected = if peer_ref.id.kind() == PeerKind::Channel {
                    client
                        .invoke(&tl::functions::channels::DeleteMessages {
                            channel: peer_ref.into(),
                            id: message_ids.clone(),
                        })
                        .await
                } else {
                    client
                        .invoke(&tl::functions::messages::DeleteMessages {
                            revoke,
                            id: message_ids.clone(),
                        })
                        .await
                }
                .map_err(|e| invocation_payload(&e))?;

                let tl::enums::messages::AffectedMessages::Messages(affected) = affected;
                Ok(affected.pts_count as usize)
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err)
    }
}
