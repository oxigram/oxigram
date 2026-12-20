use super::*;

#[pymethods]
impl PyClient {
    /// Upload a sticker file of `sticker_format` (`static`, `animated` or
    /// `video`) to the chat with `user_id`, the future set's owner, for use
    /// in sticker sets (`messages.uploadMedia`); schema `file`.
    #[pyo3(signature = (user_id, sticker, sticker_format))]
    async fn upload_sticker_file(
        &self,
        user_id: i64,
        sticker: Py<PyAny>,
        sticker_format: String,
    ) -> PyResult<Schema> {
        let input = MediaInput::classify(&sticker, "sticker")?;
        let format = StickerFormat::parse(&sticker_format)?;
        self.run(move |ctx| async move {
            let owner: tl::enums::InputPeer = ctx.peer_ref(user_id).await?.into();
            let document = ctx.upload_sticker(&owner, input, format).await?;
            Ok(sticker_file_json(&document).into())
        })
        .await
    }
}
