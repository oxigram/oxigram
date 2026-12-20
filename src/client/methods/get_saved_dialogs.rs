use super::*;

#[pymethods]
impl PyClient {
    /// One page of the chats Saved Messages came from as a list of schema
    /// `saved_dialog`, newest first (`messages.getSavedDialogs`); the
    /// Python layer does the paging. `offset_peer_id` is the marked id of
    /// the chat the page starts at (`None`: the beginning).
    #[pyo3(signature = (offset_date = 0, offset_id = 0, offset_peer_id = None, limit = 100, exclude_pinned = false))]
    async fn get_saved_dialogs(
        &self,
        offset_date: i32,
        offset_id: i32,
        offset_peer_id: Option<i64>,
        limit: i32,
        exclude_pinned: bool,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let offset_peer = match offset_peer_id {
                Some(id) => ctx.peer_ref(id).await?.into(),
                None => tl::enums::InputPeer::Empty,
            };
            let dialogs = ctx
                .invoke(&tl::functions::messages::GetSavedDialogs {
                    exclude_pinned,
                    parent_peer: None,
                    offset_date,
                    offset_id,
                    offset_peer,
                    limit,
                    hash: 0,
                })
                .await?;
            match &dialogs {
                tl::enums::messages::SavedDialogs::Dialogs(d) => {
                    ctx.ingest_wire(d.users.clone(), d.chats.clone()).await;
                }
                tl::enums::messages::SavedDialogs::Slice(d) => {
                    ctx.ingest_wire(d.users.clone(), d.chats.clone()).await;
                }
                tl::enums::messages::SavedDialogs::NotModified(_) => {}
            }
            Ok(saved_dialogs_json(&dialogs).into())
        })
        .await
    }
}
