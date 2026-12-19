use super::*;

#[pymethods]
impl PyClient {
    /// Pin a message in a chat. In private chats it is pinned for both
    /// sides only with `both_sides`. Returns the service message announcing
    /// the pin as JSON (schema `message`), or `None` when Telegram sends
    /// none.
    #[pyo3(signature = (chat_id, message_id, disable_notification = false, both_sides = false))]
    async fn pin_chat_message(
        &self,
        chat_id: i64,
        message_id: i32,
        disable_notification: bool,
        both_sides: bool,
    ) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Option<Value>, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let updates = client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent: disable_notification,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: false,
                        pm_oneside: !both_sides,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;
                Ok((first_new_message_json(&updates), refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.map(|message| message.to_string()))
    }
}
