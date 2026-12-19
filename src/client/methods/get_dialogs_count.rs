use super::*;

#[pymethods]
impl PyClient {
    /// The number of dialogs (only pinned ones with `pinned_only`). A
    /// `messages.dialogs` reply has no count field, so its page length is
    /// used (as Pyrogram does).
    #[pyo3(signature = (pinned_only = false))]
    async fn get_dialogs_count(&self, pinned_only: bool) -> PyResult<usize> {
        self.run(move |ctx| async move {
            if pinned_only {
                let res = ctx
                    .client
                    .invoke(&tl::functions::messages::GetPinnedDialogs { folder_id: 0 })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let tl::enums::messages::PeerDialogs::Dialogs(pinned) = res;
                ctx.ingest_wire(pinned.users, pinned.chats).await;
                return Ok(pinned.dialogs.len());
            }

            let res = ctx
                .client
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
                // Only answers hashed requests; handled for completeness.
                tl::enums::messages::Dialogs::NotModified(r) => {
                    (r.count as usize, Vec::new(), Vec::new())
                }
            };
            ctx.ingest_wire(users, chats).await;
            Ok(count)
        })
        .await
    }
}
