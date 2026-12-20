use super::*;

#[pymethods]
impl PyClient {
    /// Make the custom emoji `custom_emoji_id` the thumbnail of the custom
    /// emoji set `name` (`stickers.setStickerSetThumb` with
    /// `thumb_document_id`); none drops it, and the set shows its first
    /// custom emoji.
    #[pyo3(signature = (name, custom_emoji_id = None))]
    async fn set_custom_emoji_sticker_set_thumbnail(
        &self,
        name: String,
        custom_emoji_id: Option<i64>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::SetStickerSetThumb {
                stickerset: short_name_set(name),
                thumb: None,
                thumb_document_id: Some(custom_emoji_id.unwrap_or(0)),
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
