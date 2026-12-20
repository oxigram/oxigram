use super::*;

#[pymethods]
impl PyClient {
    /// Delete the sticker set `name`, made by the bot
    /// (`stickers.deleteStickerSet`).
    #[pyo3(signature = (name))]
    async fn delete_sticker_set(&self, name: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::DeleteStickerSet {
                stickerset: short_name_set(name),
            })
            .await
        })
        .await
    }
}
