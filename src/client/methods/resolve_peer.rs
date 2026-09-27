//! `PyClient::resolve_peer` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Resolve a marked (Bot API) chat id into the raw `InputPeer` fields
    /// — Pyrogram's `resolve_peer`, the companion of `raw_invoke`. The
    /// JSON carries the peer kind, its bare id and its access hash, i.e.
    /// exactly what `InputPeerUser` / `InputPeerChat` / `InputPeerChannel`
    /// take, so the Python layer can build the raw object its `invoke`
    /// calls need.
    ///
    /// The cache goes first (a peer seen in an update or a send costs
    /// nothing); a miss resolves over the raw wire — the same
    /// `users.getUsers` / `messages.getChats` / `channels.getChannels`
    /// ambient re-fetch Pyrogram does — and the resolved ref is cached so
    /// the round trip happens once. `PEER_ID_INVALID` surfaces when
    /// Telegram does not know the peer (never seen, deleted account,
    /// wrong prefix).
    async fn resolve_peer(&self, chat_id: i64) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                Ok((input_peer_json(peer_ref)?, vec![(chat_id, peer_ref)]))
            })
            .await
            .map_err(native_task_panic)?;

        let (value, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(value.to_string())
    }
}
