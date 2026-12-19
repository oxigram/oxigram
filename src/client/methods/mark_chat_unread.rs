use super::*;

#[pymethods]
impl PyClient {
    /// Mark a dialog as unread.
    #[pyo3(signature = (chat_id))]
    async fn mark_chat_unread(&self, chat_id: i64) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke(&tl::functions::messages::MarkDialogUnread {
                unread: true,
                parent_peer: None,
                peer: tl::enums::InputDialogPeer::Peer(tl::types::InputDialogPeer {
                    peer: peer_ref.into(),
                }),
            })
            .await
        })
        .await
    }
}
