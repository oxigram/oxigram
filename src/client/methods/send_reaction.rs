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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<PeerRefs> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                // Pyrogram's contract: an empty emoji retracts the reaction
                // (no reaction vector on the wire).
                let reaction = (!emoji.is_empty()).then(|| {
                    vec![tl::enums::Reaction::Emoji(tl::types::ReactionEmoji {
                        emoticon: emoji.clone(),
                    })]
                });

                let updates = client
                    .invoke(&tl::functions::messages::SendReaction {
                        big,
                        add_to_recent: false,
                        peer: peer_ref.into(),
                        msg_id: message_id,
                        reaction,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // The reply carries the peer lists the reaction update
                // rides on — ingest them so nothing the wire returned is lost.
                Ok(ingest_updates(&client, &session, &peers_full, &updates).await)
            })
            .await
            .map_err(native_task_panic)?;

        let refs = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(true)
    }
}
