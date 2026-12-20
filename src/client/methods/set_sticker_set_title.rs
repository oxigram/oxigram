use super::*;

#[pymethods]
impl PyClient {
    /// Rename the sticker set `name` to `title` (`stickers.renameStickerSet`).
    #[pyo3(signature = (name, title))]
    async fn set_sticker_set_title(&self, name: String, title: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::RenameStickerSet {
                stickerset: short_name_set(name),
                title,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
