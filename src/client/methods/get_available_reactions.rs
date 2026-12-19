use super::*;

#[pymethods]
impl PyClient {
    /// Every emoji reaction Telegram offers, as a JSON list of
    /// `{"emoji", "title", "is_premium", "is_active"}`.
    async fn get_available_reactions(&self) -> PyResult<String> {
        self.run(move |ctx| async move {
            let reactions = match ctx
                .invoke(&tl::functions::messages::GetAvailableReactions { hash: 0 })
                .await?
            {
                tl::enums::messages::AvailableReactions::Reactions(r) => r.reactions,
                tl::enums::messages::AvailableReactions::NotModified => Vec::new(),
            };
            let reactions: Vec<Value> = reactions
                .iter()
                .map(|tl::enums::AvailableReaction::Reaction(r)| {
                    json!({
                        "emoji": r.reaction,
                        "title": r.title,
                        "is_premium": r.premium,
                        "is_active": !r.inactive,
                    })
                })
                .collect();
            Ok(Value::from(reactions).to_string())
        })
        .await
    }
}
