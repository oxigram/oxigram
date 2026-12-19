use super::*;

#[pymethods]
impl PyClient {
    /// The stickers behind custom emoji ids, as a JSON array of `sticker`.
    #[pyo3(signature = (custom_emoji_ids))]
    async fn get_custom_emoji_stickers(&self, custom_emoji_ids: Vec<i64>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let documents = ctx
                .invoke(&tl::functions::messages::GetCustomEmojiDocuments {
                    document_id: custom_emoji_ids,
                })
                .await?;
            let stickers: Vec<Value> = documents
                .iter()
                .filter_map(custom_emoji_sticker_json)
                .collect();
            Ok(Value::from(stickers).to_string())
        })
        .await
    }
}
