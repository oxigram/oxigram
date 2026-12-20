use super::*;

#[pymethods]
impl PyClient {
    /// Delete the Saved Messages that came from `chat_id`, only those sent
    /// from `min_date` and up to `max_date` when given
    /// (`messages.deleteSavedHistory`, repeated until done). True when
    /// anything was deleted.
    #[pyo3(signature = (chat_id, min_date = None, max_date = None))]
    async fn delete_saved_history(
        &self,
        chat_id: i64,
        min_date: Option<i32>,
        max_date: Option<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let mut deleted = false;
            loop {
                let tl::enums::messages::AffectedHistory::History(affected) = ctx
                    .invoke(&tl::functions::messages::DeleteSavedHistory {
                        parent_peer: None,
                        peer: peer.clone(),
                        max_id: 0,
                        min_date,
                        max_date,
                    })
                    .await?;
                deleted |= affected.pts_count > 0;
                if affected.offset <= 0 {
                    return Ok(deleted);
                }
            }
        })
        .await
    }
}
