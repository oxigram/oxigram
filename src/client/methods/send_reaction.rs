//! `PyClient::send_reaction` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Send (or, with an empty `emoji`, retract) a reaction on a message —
    /// `messages.sendReaction` with a single emoji reaction, Pyrogram's
    /// exact mapping. Returns `True` on success, Pyrogram's contract.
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

            // Pyrogram's contract: an empty emoji retracts the reaction (no
            // reaction vector on the wire).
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

            // The reply carries the peer lists the reaction update rides on
            // — ingest them so nothing the wire returned is lost.
            ctx.ingest_updates(&updates).await;
            Ok(true)
        })
        .await
    }
}
