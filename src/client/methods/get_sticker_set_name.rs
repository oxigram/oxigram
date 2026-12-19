use super::*;

#[pymethods]
impl PyClient {
    /// The short name of the sticker set `(set_id, access_hash)` names.
    #[pyo3(signature = (set_id, access_hash))]
    async fn get_sticker_set_name(&self, set_id: i64, access_hash: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let tl::enums::messages::StickerSet::Set(set) = ctx
                .invoke(&tl::functions::messages::GetStickerSet {
                    stickerset: tl::enums::InputStickerSet::Id(tl::types::InputStickerSetId {
                        id: set_id,
                        access_hash,
                    }),
                    hash: 0,
                })
                .await?
            else {
                return Err(err_payload("other", "the sticker set did not change"));
            };
            let tl::enums::StickerSet::Set(set) = set.set;
            Ok(set.short_name)
        })
        .await
    }
}
