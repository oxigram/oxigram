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
        self.run(move |ctx| async move {
            let res = match ctx
                .client
                .invoke(&tl::functions::contacts::ResolveUsername {
                    username,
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

            let peers = ctx.ingest_wire(res.users, res.chats).await;
            let peer_id = PeerId::from(res.peer);
            let peer = peers
                .iter()
                .find(|peer| peer.id() == peer_id)
                .ok_or_else(|| err_payload("other", "resolved peer missing from response"))?;
            Ok(Some(peer_json(peer).to_string()))
        })
        .await
    }
}
