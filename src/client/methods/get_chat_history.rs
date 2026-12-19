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
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let res = ctx
                .client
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
            ctx.ingest_wire(users.clone(), chats.clone()).await;
            let messages: Vec<Value> = messages
                .iter()
                .map(|message| raw_message_json(message, &users, &chats))
                .collect();
            Ok(Value::Array(messages).to_string())
        })
        .await
    }
}
