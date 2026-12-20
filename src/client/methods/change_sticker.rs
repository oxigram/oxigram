use super::*;

#[pymethods]
impl PyClient {
    /// Change a sticker of a set the bot made (`stickers.changeSticker`):
    /// its emoji, its comma-separated search `keywords` or its
    /// `mask_position`. Only what is given changes; an empty `keywords`
    /// removes them.
    #[pyo3(signature = (sticker, emoji = None, keywords = None, mask_position = None))]
    async fn change_sticker(
        &self,
        sticker: String,
        emoji: Option<String>,
        keywords: Option<String>,
        mask_position: Option<Arg<MaskPositionArg>>,
    ) -> PyResult<bool> {
        let mask_position = mask_position.map(|Arg(mask)| mask);
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::stickers::ChangeSticker {
                sticker: sticker_document(&sticker)?,
                emoji,
                mask_coords: mask_position
                    .as_ref()
                    .map(MaskPositionArg::coords)
                    .transpose()?,
                keywords,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
