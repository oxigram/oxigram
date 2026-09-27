//! `PyClient::get_dialogs_count` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// The number of dialogs the account has — Pyrogram's
    /// `get_dialogs_count` figure: a one-dialog `messages.getDialogs`
    /// window (`messages.dialogs` carries no count, so the page length is
    /// all it says), or `messages.getPinnedDialogs`'s dialog list length
    /// when `pinned_only` is set.
    #[pyo3(signature = (pinned_only = false))]
    async fn get_dialogs_count(&self, pinned_only: bool) -> PyResult<usize> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<(usize, PeerRefs)> = handle
            .spawn(async move {
                if pinned_only {
                    let res = client
                        .invoke(&tl::functions::messages::GetPinnedDialogs { folder_id: 0 })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::PeerDialogs::Dialogs(pinned) = res;
                    let refs = ingest_peers(
                        &session,
                        &peers_full,
                        &wire_peers(&client, pinned.users, pinned.chats),
                    )
                    .await;
                    return Ok((pinned.dialogs.len(), refs));
                }

                let res = client
                    .invoke(&tl::functions::messages::GetDialogs {
                        exclude_pinned: false,
                        folder_id: None,
                        offset_date: 0,
                        offset_id: 0,
                        offset_peer: tl::enums::InputPeer::Empty,
                        limit: 1,
                        hash: 0,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let (count, users, chats) = match res {
                    tl::enums::messages::Dialogs::Dialogs(r) => (r.dialogs.len(), r.users, r.chats),
                    tl::enums::messages::Dialogs::Slice(r) => (r.count as usize, r.users, r.chats),
                    // hash-addressed requests only; the Python layer never
                    // sends one — the count it carries is all there is to say.
                    tl::enums::messages::Dialogs::NotModified(r) => {
                        (r.count as usize, Vec::new(), Vec::new())
                    }
                };
                let refs =
                    ingest_peers(&session, &peers_full, &wire_peers(&client, users, chats)).await;
                Ok((count, refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (count, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(count)
    }
}
