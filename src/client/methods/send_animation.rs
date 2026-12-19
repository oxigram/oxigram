use super::*;

#[pymethods]
impl PyClient {
    /// Send an animation (GIF). Returns the sent message JSON (schema `message`).
    #[pyo3(signature = (chat_id, animation, caption = "", unsave = false, entities_json = None, has_spoiler = false, duration = 0.0, width = 0, height = 0, thumb = None, file_name = None, disable_notification = false, schedule_date = None, protect_content = false, reply_to = None, reply_markup_json = None, progress = None))]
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
        reply_to: Option<String>,
        reply_markup_json: Option<String>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<String> {
        let reply_to = ReplyTo::from_json(reply_to.as_deref())?;
        let message = self
            .send_media_message(
                chat_id,
                MediaKind::Animation,
                MediaSend {
                    thumb,
                    caption: caption.to_string(),
                    entities_json,
                    fields: MediaFields {
                        progress,
                        file_name,
                        spoiler: has_spoiler,
                        duration,
                        width,
                        height,
                        ..MediaFields::default()
                    },
                    ..MediaSend::new(animation)
                },
                SendOptions {
                    silent: disable_notification,
                    schedule_date,
                    noforwards: protect_content,
                    reply_to,
                },
                reply_markup_json,
            )
            .await?;

        // `unsave`: remove the GIF from the account's saved GIFs.
        if unsave {
            let value: Value = serde_json::from_str(&message)
                .map_err(|e| config_err(format!("internal: bad echo: {e}")))?;
            if let Some(file_id) = value.pointer("/animation/file_id").and_then(Value::as_str) {
                let Ok((id, access_hash, file_reference)) =
                    unpack_file_id_of_type(file_id, FILE_TYPE_ANIMATION)
                else {
                    return Ok(message);
                };
                // Best effort: the send already succeeded.
                let _ = self
                    .run(move |ctx| async move {
                        ctx.client
                            .invoke(&tl::functions::messages::SaveGif {
                                id: tl::enums::InputDocument::Document(tl::types::InputDocument {
                                    id,
                                    access_hash,
                                    file_reference,
                                }),
                                unsave: true,
                            })
                            .await
                            .map(|_| ())
                            .map_err(|e| invocation_payload(&e))
                    })
                    .await;
            }
        }
        Ok(message)
    }
}
