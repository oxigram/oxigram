use super::*;

#[pymethods]
impl PyClient {
    /// The identities the account can send as in a chat, as a JSON list of
    /// `chat` objects.
    #[pyo3(signature = (chat_id))]
    async fn get_send_as_chats(&self, chat_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::channels::SendAsPeers::Peers(reply) = ctx
                .invoke(&tl::functions::channels::GetSendAs {
                    for_paid_reactions: false,
                    for_live_stories: false,
                    peer: peer_ref.into(),
                })
                .await?;
            let peers = ctx.ingest_wire(reply.users, reply.chats).await;
            let chats: Vec<Value> = reply
                .peers
                .iter()
                .filter_map(|tl::enums::SendAsPeer::Peer(send_as)| {
                    let id = PeerId::from(send_as.peer.clone());
                    peers.iter().find(|peer| peer.id() == id).map(peer_json)
                })
                .collect();
            Ok(Value::from(chats).to_string())
        })
        .await
    }
}
