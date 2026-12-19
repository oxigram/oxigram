use super::*;

#[pymethods]
impl PyClient {
    /// Send an emoji reaction to a message, or retract ours with an empty
    /// `emoji`. Returns `True` on success.
    #[pyo3(signature = (chat_id, message_id, emoji = "", big = false))]
    async fn send_reaction(
        &self,
        chat_id: i64,
        message_id: i32,
        emoji: &str,
        big: bool,
    ) -> PyResult<bool> {
        let emoji = emoji.to_string();
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            let reaction = (!emoji.is_empty()).then(|| {
                vec![tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                    emoticon: emoji,
                })]
            });

            let updates = ctx
                .client
                .invoke(&tl::functions::messages::SendReaction {
                    big,
                    add_to_recent: false,
                    peer: peer_ref.into(),
                    msg_id: message_id,
                    reaction,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            ctx.ingest_updates(&updates).await;
            Ok(true)
        })
        .await
    }
}
