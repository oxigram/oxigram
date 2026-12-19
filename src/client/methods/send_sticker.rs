use super::*;

#[pymethods]
impl PyClient {
    /// Send a static `.webp` or animated `.tgs` sticker. Returns the sent
    /// message.
    #[pyo3(signature = (chat_id, sticker, file_name = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress = None))]
    async fn send_sticker(
        &self,
        chat_id: i64,
        sticker: Py<PyAny>,
        file_name: Option<String>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        progress: Option<Py<PyAny>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        self.send_media_message(
            chat_id,
            MediaKind::Sticker,
            MediaSend {
                fields: MediaFields {
                    progress,
                    file_name,
                    ..MediaFields::default()
                },
                ..MediaSend::new(sticker)
            },
            options,
            reply_markup,
        )
        .await
    }
}
