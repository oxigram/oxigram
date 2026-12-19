//! `PyClient::send_animation` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send an animation (GIF). Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, animation, caption = "", unsave = false, entities_json = None, has_spoiler = false, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_animation(
        &self,
        chat_id: i64,
        animation: Py<PyAny>,
        caption: &str,
        unsave: bool,
        entities_json: Option<String>,
        has_spoiler: bool,
        duration: f64,
        width: i32,
        height: i32,
        thumb: Option<Py<PyAny>>,
        file_name: Option<String>,
        disable_notification: bool,
        schedule_date: Option<i32>,
        protect_content: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let message = self
            .send_document_family(
                chat_id,
                animation,
                thumb,
                file_name,
                caption,
                entities_json,
                has_spoiler,
                None, // animations carry no ttl
                duration,
                width,
                height,
                false,
                None,
                None,
                false,
                FILE_TYPE_ANIMATION,
                MediaKind::Animation,
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                },
                reply_to_message_id,
                reply_markup_json,
            )
            .await?;

        // Pyrogram's `unsave`: drop the GIF from the chat's saved ones.
        if unsave {
            let value: Value = serde_json::from_str(&message)
                .map_err(|e| config_err(format!("internal: bad echo: {e}")))?;
            if let Some(file_id) = value.pointer("/animation/file_id").and_then(Value::as_str) {
                let Ok((id, access_hash, file_reference)) =
                    unpack_document_file_id(file_id, FILE_TYPE_ANIMATION)
                else {
                    return Ok(message);
                };
                let client = self.client.clone();
                let handle = runtime().handle().clone();
                let _ = handle
                    .spawn(async move {
                        client
                            .invoke(&tl::functions::messages::SaveGif {
                                id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                                    id,
                                    access_hash,
                                    file_reference,
                                }),
                                unsave: true,
                            })
                            .await
                    })
                    .await;
            }
        }
        Ok(message)
    }
}
