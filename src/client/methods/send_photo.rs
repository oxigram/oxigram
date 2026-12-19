//! `PyClient::send_photo` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send a photo; `photo` is one of Pyrogram's four input kinds — a
    /// local file path, raw bytes (uploaded under `file_name`), an HTTP(S)
    /// URL (fetched by Telegram), or an existing photo `file_id` — resolved
    /// in exactly Pyrogram's order (existing file, then URL, then file_id).
    /// Returns the sent message JSON (schema `message`), photo media included.
    ///
    /// Same raw-wire policy as `send_message`: only the upload mechanics go
    /// through grammers' `upload_stream` (chunking, md5, parallel big-file
    /// parts — its replies are bare bools, nothing schema-visible is
    /// dropped); the send itself is a raw `messages.sendMedia`, so the
    /// reply envelope's peer lists are ingested and the message JSON is
    /// built from what the wire echoed.
    #[pyo3(signature = (chat_id, photo, file_name = None, caption = "", has_spoiler = false, ttl_seconds = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None, entities_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_photo(
        &self,
        chat_id: i64,
        photo: Py<PyAny>,
        file_name: Option<String>,
        caption: &str,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
        entities_json: Option<String>,
    ) -> PyResult<String> {
        let caption = caption.to_string();
        // The caption's entity list (the Python layer's Pyrogram-dialect
        // parser) overrides the parse mode, like every other send.
        let entities = entities_from_json(entities_json.as_deref())?;
        // Pyrogram's photo resolution order, classified while the GIL is
        // held (the coroutine's first poll).
        let input = MediaInput::classify(&photo, "photo")?;

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let media = match input {
                    MediaInput::File(path) => {
                        let path = std::path::PathBuf::from(path);
                        let data = std::fs::read(&path).map_err(|e| {
                            err_payload(
                                "io",
                                format!("failed to read photo {}: {e}", path.display()),
                            )
                        })?;
                        // Pyrogram uploads under the local file's name —
                        // Telegram checks the extension to accept it as a photo.
                        let name = path
                            .file_name()
                            .map(|n| n.to_string_lossy().into_owned())
                            .unwrap_or_else(|| "photo.jpg".to_string());
                        uploaded_photo(&client, data, name, has_spoiler, ttl_seconds).await?
                    }
                    MediaInput::Bytes(data) => {
                        let name = file_name.unwrap_or_else(|| "photo.jpg".to_string());
                        uploaded_photo(&client, data, name, has_spoiler, ttl_seconds).await?
                    }
                    // Telegram fetches the image itself; the echo carries the
                    // photo it produced.
                    MediaInput::Url(url) => {
                        tl::enums::InputMedia::PhotoExternal(tl::types::InputMediaPhotoExternal {
                            spoiler: has_spoiler,
                            url,
                            ttl_seconds,
                        })
                    }
                    // The stateless re-send: the packed file_id carries the
                    // photo's identity (id, access hash, reference).
                    MediaInput::FileId(file_id) => {
                        let (id, access_hash, file_reference) =
                            unpack_file_id_of_type(&file_id, FILE_TYPE_PHOTO)?;
                        tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                            spoiler: has_spoiler,
                            live_photo: false,
                            id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                                id,
                                access_hash,
                                file_reference,
                            }),
                            ttl_seconds,
                            video: None,
                        })
                    }
                };

                send_media_and_echo(
                    &client,
                    &session,
                    &peers_full,
                    cached,
                    chat_id,
                    media,
                    &caption,
                    entities,
                    SendOptions {
                        silent: disable_notification,
                        schedule_date,
                        noforwards: protect_content,
                    },
                    reply_to_message_id,
                    reply_markup,
                    crate::convert::MEDIA_KIND_PHOTO,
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
