//! `PyClient::get_messages` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Fetch messages by id as a JSON array of `message`: `message_ids`
    /// fetches the messages themselves, `reply_to_message_ids` the
    /// messages those ids reply to (Pyrogram's `get_messages` contract —
    /// the `replies` chaining lives in the Python layer, like Pyrogram's).
    ///
    /// Raw `messages.getMessages` / `channels.getMessages` — the same
    /// split by peer kind Pyrogram makes: private chats and basic groups
    /// share the account's global id sequence, so `messages.getMessages`
    /// needs no peer, while supergroups and channels number their
    /// messages per channel and take the `InputChannel`. The reply's peer
    /// lists are ingested (session + metadata caches) and every message
    /// is built from the raw wire (`messages.Messages` envelope).
    #[pyo3(signature = (chat_id, message_ids = None, reply_to_message_ids = None))]
    async fn get_messages(
        &self,
        chat_id: i64,
        message_ids: Option<Vec<i32>>,
        reply_to_message_ids: Option<Vec<i32>>,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                // Pyrogram contract: message ids win when both forms are
                // given; an empty list is no list. Validated before the
                // peer resolution so a bad call fails without a wire trip.
                let message_ids = message_ids.filter(|ids| !ids.is_empty());
                let reply_to_message_ids = reply_to_message_ids.filter(|ids| !ids.is_empty());
                let (ids, reply_lookup) = match (message_ids, reply_to_message_ids) {
                    (Some(ids), _) => (ids, false),
                    (None, Some(ids)) => (ids, true),
                    (None, None) => {
                        return Err(err_payload(
                            "config",
                            "no message ids: pass message_ids or reply_to_message_ids",
                        ))
                    }
                };
                let ids: Vec<tl::enums::InputMessage> = ids
                    .into_iter()
                    .map(|id| {
                        if reply_lookup {
                            tl::enums::InputMessage::ReplyTo(tl::types::InputMessageReplyTo { id })
                        } else {
                            tl::enums::InputMessage::Id(tl::types::InputMessageId { id })
                        }
                    })
                    .collect();

                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                let res = match peer_ref.id.kind() {
                    PeerKind::Channel => client
                        .invoke(&tl::functions::channels::GetMessages {
                            channel: peer_ref.into(),
                            id: ids,
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?,
                    _ => client
                        .invoke(&tl::functions::messages::GetMessages { id: ids })
                        .await
                        .map_err(|e| invocation_payload(&e))?,
                };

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
