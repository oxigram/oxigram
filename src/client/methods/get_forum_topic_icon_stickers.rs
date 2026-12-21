use super::*;

#[pymethods]
impl PyClient {
    /// The custom emoji any user may set as a forum topic's icon, as schema
    /// `sticker_set` (the default topic icons set).
    async fn get_forum_topic_icon_stickers(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::messages::GetStickerSet {
                    stickerset: tl::enums::InputStickerSet::EmojiDefaultTopicIcons,
                    hash: 0,
                })
                .await?;
            Ok(sticker_set_json(&reply).into())
        })
        .await
    }
}
