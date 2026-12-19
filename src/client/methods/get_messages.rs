use super::*;

#[pymethods]
impl PyClient {
    /// Fetch messages as a JSON array of `message`: those in `message_ids`,
    /// or else the messages that `reply_to_message_ids` reply to.
    #[pyo3(signature = (chat_id, message_ids = None, reply_to_message_ids = None))]
    async fn get_messages(
        &self,
        chat_id: i64,
        message_ids: Option<Vec<i32>>,
        reply_to_message_ids: Option<Vec<i32>>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            // An empty list counts as none. Checked before resolving the
            // peer so a bad call costs no round trip.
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

            let peer_ref = ctx.peer_ref(chat_id).await?;

            // Only channels number messages per chat; other ids are global.
            let res = match peer_ref.id.kind() {
                PeerKind::Channel => ctx
                    .client
                    .invoke(&tl::functions::channels::GetMessages {
                        channel: peer_ref.into(),
                        id: ids,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?,
                _ => ctx
                    .client
                    .invoke(&tl::functions::messages::GetMessages { id: ids })
                    .await
                    .map_err(|e| invocation_payload(&e))?,
            };

            let (messages, users, chats) = messages_envelope_parts(&res);
            ctx.ingest_wire(users.to_vec(), chats.to_vec()).await;
            let messages: Vec<Value> = messages
                .iter()
                .map(|message| raw_message_json(message, users, chats))
                .collect();
            Ok(Value::Array(messages).to_string())
        })
        .await
    }
}
