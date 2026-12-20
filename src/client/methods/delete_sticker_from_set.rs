use super::*;

#[pymethods]
impl PyClient {
    /// Remove the sticker `sticker` (a file_id) from its set
    /// (`stickers.removeStickerFromSet`).
    #[pyo3(signature = (sticker))]
    async fn delete_sticker_from_set(&self, sticker: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::RemoveStickerFromSet {
                sticker: sticker_document(&sticker)?,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
