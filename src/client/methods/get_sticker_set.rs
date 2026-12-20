use super::*;

#[pymethods]
impl PyClient {
    /// The sticker set with the short `name` (`messages.getStickerSet`), as
    /// schema `sticker_set`.
    #[pyo3(signature = (name))]
    async fn get_sticker_set(&self, name: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::messages::GetStickerSet {
                    stickerset: short_name_set(name),
                    hash: 0,
                })
                .await?;
            Ok(sticker_set_json(&reply).into())
        })
        .await
    }
}
