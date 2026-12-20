use super::*;

#[pymethods]
impl PyClient {
    /// Set the thumbnail of the sticker set `name`, owned by `user_id`
    /// (`stickers.setStickerSetThumb`): `thumbnail` (a local path, bytes, a
    /// URL or a file_id) in `format`, uploaded to the owner's chat; none
    /// drops it, and the set shows its first sticker.
    #[pyo3(signature = (name, user_id, format, thumbnail = None))]
    async fn set_sticker_set_thumbnail(
        &self,
        name: String,
        user_id: i64,
        format: String,
        thumbnail: Option<Py<PyAny>>,
    ) -> PyResult<bool> {
        let input = MediaInput::classify_opt(thumbnail, "thumbnail")?;
        let format = StickerFormat::parse(&format)?;
        self.run(move |ctx| async move {
            let thumb = match input {
                Some(input) => {
                    let owner: tl::enums::InputPeer = ctx.peer_ref(user_id).await?.into();
                    ctx.sticker_input_document(&owner, input, format).await?
                }
                None => tl::enums::InputDocument::Empty,
            };
            ctx.invoke(&tl::functions::stickers::SetStickerSetThumb {
                stickerset: short_name_set(name),
                thumb: Some(thumb),
                thumb_document_id: None,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
