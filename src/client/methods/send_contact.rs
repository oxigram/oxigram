//! `PyClient::send_contact` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a phone contact — `messages.sendMedia` with an
    /// `inputMediaContact`, Pyrogram's exact mapping (a missing last name
    /// or vcard becomes the empty string the wire wants). Returns the sent
    /// message JSON (schema `message`), the contact media included.
    ///
    /// Same raw-wire policy as `send_message`: the send itself is a raw
    /// `messages.sendMedia`, so the reply envelope's peer lists are
    /// ingested and the message JSON is built from what the wire echoed.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (chat_id, phone_number, first_name, last_name = None, vcard = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    async fn send_contact(
        &self,
        chat_id: i64,
        phone_number: String,
        first_name: String,
        last_name: Option<String>,
        vcard: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let media = tl::enums::InputMedia::Contact(tl::types::InputMediaContact {
                    phone_number,
                    first_name,
                    // Pyrogram's send_contact: `last_name or ""`, `vcard or ""`.
                    last_name: last_name.unwrap_or_default(),
                    vcard: vcard.unwrap_or_default(),
                });

                // A contact sends an empty message — no caption path; the
                // echo carries the contact.
                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    "",
                    Vec::new(),
                    SendOptions {
                        silent: disable_notification,
                        schedule_date,
                        noforwards: protect_content,
                    },
                    reply_to_message_id,
                    reply_markup,
                    crate::convert::MEDIA_KIND_CONTACT,
                )
                .await
            })
            .await
            .map_err(native_task_panic)?;

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }
}
