//! `PyClient::get_dialogs` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// One page of the account's dialog list as a JSON array of `dialog`,
    /// newest first — the window `messages.getDialogs` serves. The
    /// generator that pages through the whole list (advancing the offsets
    /// to the last dialog's top message) lives in the Python layer,
    /// exactly Pyrogram's `get_dialogs`.
    ///
    /// `offset_peer_id` is the marked chat id of the peer the window
    /// starts at; `None` is the wire's `inputPeerEmpty` (the very
    /// beginning of the list).
    #[pyo3(signature = (offset_date = 0, offset_id = 0, offset_peer_id = None, limit = 100))]
    async fn get_dialogs(
        &self,
        offset_date: i32,
        offset_id: i32,
        offset_peer_id: Option<i64>,
        limit: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let offset_peer = match offset_peer_id {
                Some(id) => ctx.peer_ref(id).await?.into(),
                // the very beginning of the dialog list
                None => tl::enums::InputPeer::Empty,
            };

            let res = ctx
                .client
                .invoke(&tl::functions::messages::GetDialogs {
                    exclude_pinned: false,
                    folder_id: None,
                    offset_date,
                    offset_id,
                    offset_peer,
                    limit,
                    hash: 0,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;

            let (dialogs, messages, users, chats) = match res {
                tl::enums::messages::Dialogs::Dialogs(r) => {
                    (r.dialogs, r.messages, r.users, r.chats)
                }
                tl::enums::messages::Dialogs::Slice(r) => (r.dialogs, r.messages, r.users, r.chats),
                // hash-addressed requests only; the Python layer never
                // sends one — treat it as an empty page.
                tl::enums::messages::Dialogs::NotModified(_) => {
                    (Vec::new(), Vec::new(), Vec::new(), Vec::new())
                }
            };
            ctx.ingest_wire(users.clone(), chats.clone()).await;
            // `dialogFolder`s are folder headers, not conversations —
            // exactly the entries Pyrogram's parser skips.
            let dialogs: Vec<Value> = dialogs
                .iter()
                .filter_map(|dialog| match dialog {
                    tl::enums::Dialog::Dialog(dialog) => {
                        Some(dialog_json(dialog, &messages, &users, &chats))
                    }
                    tl::enums::Dialog::Folder(_) => None,
                })
                .collect();
            Ok(Value::Array(dialogs).to_string())
        })
        .await
    }
}
