//! `PyClient::resolve_username` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Resolve a @username (without the @) into a chat JSON, caching its ref.
    ///
    /// Raw `contacts.resolveUsername`: the `resolvedPeer` carries the peer
    /// *and* its users/chats lists — all of them are ingested, like
    /// grammers' method does, but with the wire response in hand.
    async fn resolve_username(&self, username: String) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<Option<(Value, PeerRefs)>> = handle
            .spawn(async move {
                let res = match client
                    .invoke(&tl::functions::contacts::ResolveUsername {
                        username: username.clone(),
                        referer: None,
                    })
                    .await
                {
                    Ok(res) => res,
                    // grammers maps this to "no such username".
                    Err(e) if e.is("USERNAME_NOT_OCCUPIED") => return Ok(None),
                    Err(e) => return Err(invocation_payload(&e)),
                };
                let tl::enums::contacts::ResolvedPeer::Peer(res) = res;

                let peers = wire_peers(&client, res.users, res.chats);
                let refs = ingest_peers(&session, &peers_full, &peers).await;
                let peer_id = PeerId::from(res.peer);
                let peer = peers
                    .iter()
                    .find(|peer| peer.id() == peer_id)
                    .cloned()
                    .ok_or_else(|| err_payload("other", "resolved peer missing from response"))?;
                Ok(Some((peer_json(&peer), refs)))
            })
            .await
            .map_err(native_task_panic)?;

        match result.map_err(to_py_err)? {
            Some((chat, refs)) => {
                self.cache_extend(refs);
                Ok(Some(chat.to_string()))
            }
            None => Ok(None),
        }
    }
}
