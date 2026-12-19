use super::*;

#[pymethods]
impl PyClient {
    /// Resolve a marked (Bot API) chat id into `InputPeer` fields as
    /// (peer kind, bare id, access hash), for building raw requests.
    /// Raises `PEER_ID_INVALID` when Telegram does not know the peer.
    async fn resolve_peer(&self, chat_id: i64) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            Ok(input_peer_json(peer_ref)?.into())
        })
        .await
    }
}
