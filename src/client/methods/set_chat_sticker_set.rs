use super::*;

#[pymethods]
impl PyClient {
    /// Set the sticker set of a supergroup by its short name, or remove it
    /// with `None` (`channels.setStickers`).
    #[pyo3(signature = (chat_id, name))]
    async fn set_chat_sticker_set(&self, chat_id: i64, name: Option<String>) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.channel_ref(chat_id).await?;
            ctx.invoke(&tl::functions::channels::SetStickers {
                channel: peer_ref.into(),
                stickerset: name.map_or(tl::enums::InputStickerSet::Empty, short_name_set),
            })
            .await?;
            Ok(())
        })
        .await
    }
}
