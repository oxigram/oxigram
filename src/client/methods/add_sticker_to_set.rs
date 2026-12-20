use super::*;

#[pymethods]
impl PyClient {
    /// Add `sticker` (a local path, bytes, a URL or a file_id, uploaded to
    /// the chat with the set's owner `user_id`) with its `item` to the set
    /// `name` (`stickers.addStickerToSet`).
    #[pyo3(signature = (user_id, name, sticker, item: "dict[str, Any]"))]
    async fn add_sticker_to_set(
        &self,
        user_id: i64,
        name: String,
        sticker: Py<PyAny>,
        item: Arg<StickerItemArg>,
    ) -> PyResult<bool> {
        let Arg(item) = item;
        let input = MediaInput::classify(&sticker, "sticker")?;
        self.run(move |ctx| async move {
            let owner: tl::enums::InputPeer = ctx.peer_ref(user_id).await?.into();
            let document = ctx
                .sticker_input_document(&owner, input, item.format)
                .await?;
            ctx.invoke(&tl::functions::stickers::AddStickerToSet {
                stickerset: short_name_set(name),
                sticker: item.item(document)?,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
