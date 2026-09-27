//! `PyClient::get_chat_history` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// One page of a chat's history as a JSON array of `message`, newest
    /// first — the window `messages.getHistory` serves. The generator that
    /// pages through a whole history (advancing `offset_id` to each
    /// page's last message) lives in the Python layer, exactly Pyrogram's
    /// `get_chat_history`.
    ///
    /// `offset` is the wire's `add_offset` (negative values become useful
    /// once `offset_id`/`offset_date` pick a starting point) and
    /// `offset_date` a unix timestamp.
    #[pyo3(signature = (chat_id, limit = 100, offset = 0, offset_id = 0, offset_date = 0))]
    async fn get_chat_history(
        &self,
        chat_id: i64,
        limit: i32,
        offset: i32,
        offset_id: i32,
        offset_date: i32,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                let res = client
                    .invoke(&tl::functions::messages::GetHistory {
                        peer: peer_ref.into(),
                        offset_id,
                        offset_date,
                        add_offset: offset,
                        limit,
                        max_id: 0,
                        min_id: 0,
                        hash: 0,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                let (messages, users, chats) = messages_envelope_parts(&res);
                let refs = ingest_peers(
                    &session,
                    &peers_full,
                    &wire_peers(&client, users.clone(), chats.clone()),
                )
                .await;
                let messages: Vec<Value> = messages
                    .iter()
                    .map(|message| raw_message_json(message, &users, &chats))
                    .collect();
                Ok((Value::Array(messages), refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (messages, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(messages.to_string())
    }
}
