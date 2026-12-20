use super::*;

#[pymethods]
impl PyClient {
    /// Move the sticker `sticker` (a file_id) to the zero-based `position`
    /// of its set (`stickers.changeStickerPosition`).
    #[pyo3(signature = (sticker, position))]
    async fn set_sticker_position_in_set(&self, sticker: String, position: i32) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::ChangeStickerPosition {
                sticker: sticker_document(&sticker)?,
                position,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
