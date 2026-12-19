use super::*;

#[pymethods]
impl PyClient {
    /// Move dialogs to a folder: 1 is the archive, 0 the main list.
    #[pyo3(signature = (chat_ids, folder_id))]
    async fn set_chats_folder(&self, chat_ids: Vec<i64>, folder_id: i32) -> PyResult<()> {
        self.run(move |ctx| async move {
            let mut folder_peers = Vec::with_capacity(chat_ids.len());
            for chat_id in chat_ids {
                let peer_ref = ctx.peer_ref(chat_id).await?;
                folder_peers.push(tl::enums::InputFolderPeer::Peer(
                    tl::types::InputFolderPeer {
                        peer: peer_ref.into(),
                        folder_id,
                    },
                ));
            }
            ctx.invoke_updates(&tl::functions::folders::EditPeerFolders { folder_peers })
                .await?;
            Ok(())
        })
        .await
    }
}
