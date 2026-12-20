use super::*;

#[pymethods]
impl PyClient {
    /// Store an inline result (see `inline_results`) for the user
    /// `user_id` to send from a Mini App (`messages.savePreparedInlineMessage`),
    /// to the chat kinds `chat_types` names (`"users"`, `"bots"`, `"groups"`,
    /// `"channels"`; every kind when empty). Returns schema
    /// `{id, expiration_date}`.
    #[pyo3(signature = (user_id, result: "dict[str, Any]", chat_types))]
    async fn save_prepared_inline_message(
        &self,
        user_id: i64,
        result: Arg<InlineResultArg>,
        chat_types: Vec<String>,
    ) -> PyResult<Schema> {
        let spec = ResultSpec::new(result.0)?;
        let mut peer_types = Vec::new();
        for kind in &chat_types {
            match kind.as_str() {
                "users" => peer_types.push(tl::enums::InlineQueryPeerType::Pm),
                "bots" => peer_types.push(tl::enums::InlineQueryPeerType::BotPm),
                "groups" => {
                    peer_types.push(tl::enums::InlineQueryPeerType::Chat);
                    peer_types.push(tl::enums::InlineQueryPeerType::Megagroup);
                }
                "channels" => peer_types.push(tl::enums::InlineQueryPeerType::Broadcast),
                other => return Err(config_err(format!("unknown chat type {other:?}"))),
            }
        }
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            let result = spec.resolve(&ctx.session).await?;
            let tl::enums::messages::BotPreparedInlineMessage::Message(saved) = ctx
                .invoke(&tl::functions::messages::SavePreparedInlineMessage {
                    result,
                    user_id: user.into(),
                    peer_types: (!peer_types.is_empty()).then_some(peer_types),
                })
                .await?;
            Ok(Schema(json!({
                "id": saved.id,
                "expiration_date": saved.expire_date,
            })))
        })
        .await
    }
}
