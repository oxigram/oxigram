use super::*;

#[pymethods]
impl PyClient {
    /// Telegram's suggested emoji statuses, as a JSON array of
    /// `{"custom_emoji_id", "until_date"}`.
    async fn get_default_emoji_statuses(&self) -> PyResult<String> {
        self.run(move |ctx| async move {
            let statuses = match ctx
                .invoke(&tl::functions::account::GetDefaultEmojiStatuses { hash: 0 })
                .await?
            {
                tl::enums::account::EmojiStatuses::Statuses(s) => s.statuses,
                tl::enums::account::EmojiStatuses::NotModified => Vec::new(),
            };
            let statuses: Vec<Value> = statuses
                .iter()
                .map(|status| emoji_status_json(Some(status)))
                .filter(|status| !status.is_null())
                .collect();
            Ok(Value::from(statuses).to_string())
        })
        .await
    }
}
