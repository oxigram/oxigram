use super::*;

#[pymethods]
impl PyClient {
    /// Create a sticker set owned by `user_id` (`stickers.createStickerSet`)
    /// from `stickers` (each a local path, bytes, a URL or a file_id) and
    /// their `items` (format, emoji, mask position, keywords) in the same
    /// order. `sticker_type` is `regular`, `mask` or `custom_emoji`;
    /// `needs_repainting` makes custom emoji take the text's color.
    #[pyo3(signature = (
        user_id,
        name,
        title,
        stickers,
        items: "list[dict[str, Any]]",
        sticker_type,
        needs_repainting = false
    ))]
    #[allow(clippy::too_many_arguments)]
    async fn create_new_sticker_set(
        &self,
        user_id: i64,
        name: String,
        title: String,
        stickers: Vec<Py<PyAny>>,
        items: Arg<Vec<StickerItemArg>>,
        sticker_type: String,
        needs_repainting: bool,
    ) -> PyResult<bool> {
        let Arg(items) = items;
        if stickers.len() != items.len() {
            return Err(config_err("every sticker needs its item"));
        }
        let inputs = stickers
            .iter()
            .map(|sticker| MediaInput::classify(sticker, "sticker"))
            .collect::<PyResult<Vec<_>>>()?;
        let (masks, emojis) = match sticker_type.as_str() {
            "regular" => (false, false),
            "mask" => (true, false),
            "custom_emoji" => (false, true),
            other => {
                return Err(config_err(format!(
                    "unknown sticker type {other:?}: use \"regular\", \"mask\" or \"custom_emoji\""
                )));
            }
        };
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            let owner: tl::enums::InputPeer = user.into();
            let mut set_items = Vec::with_capacity(items.len());
            for (input, item) in inputs.into_iter().zip(&items) {
                let document = ctx
                    .sticker_input_document(&owner, input, item.format)
                    .await?;
                set_items.push(item.item(document)?);
            }
            ctx.invoke(&tl::functions::stickers::CreateStickerSet {
                masks,
                emojis,
                text_color: emojis && needs_repainting,
                user_id: user.into(),
                title,
                short_name: name,
                thumb: None,
                stickers: set_items,
                software: None,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
