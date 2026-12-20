use super::*;

#[pymethods]
impl PyClient {
    /// Verify a user or chat on behalf of the bot's organization, with an
    /// optional `custom_description` and its `entities`, or with `enabled`
    /// false remove the verification (`bots.setCustomVerification`).
    #[pyo3(signature = (chat_id, enabled, custom_description = None, entities: "list[dict[str, Any]] | None" = None))]
    async fn set_custom_verification(
        &self,
        chat_id: i64,
        enabled: bool,
        custom_description: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
    ) -> PyResult<bool> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let entities = resolve_mention_entities(&ctx.session, entities).await;
            ctx.invoke(&tl::functions::bots::SetCustomVerification {
                enabled,
                bot: None,
                peer: peer.into(),
                custom_description: text_with_entities(custom_description, entities)
                    .filter(|_| enabled),
            })
            .await
        })
        .await
    }
}
