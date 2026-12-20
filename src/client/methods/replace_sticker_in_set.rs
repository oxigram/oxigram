use super::*;

#[pymethods]
impl PyClient {
    /// Replace the sticker `old_sticker` (a file_id) of a set owned by
    /// `user_id` with `sticker` and its `item`, in the same place
    /// (`stickers.replaceSticker`).
    #[pyo3(signature = (user_id, old_sticker, sticker, item: "dict[str, Any]"))]
    async fn replace_sticker_in_set(
        &self,
        user_id: i64,
        old_sticker: String,
        sticker: Py<PyAny>,
        item: Arg<StickerItemArg>,
    ) -> PyResult<bool> {
        let Arg(item) = item;
        let input = MediaInput::classify(&sticker, "sticker")?;
        self.run(move |ctx| async move {
            let old = sticker_document(&old_sticker)?;
            let owner: tl::enums::InputPeer = ctx.peer_ref(user_id).await?.into();
            let document = ctx
                .sticker_input_document(&owner, input, item.format)
                .await?;
            ctx.invoke(&tl::functions::stickers::ReplaceSticker {
                sticker: old,
                new_sticker: item.item(document)?,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
