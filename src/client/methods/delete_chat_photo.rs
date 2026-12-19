use super::*;

#[pymethods]
impl PyClient {
    /// Remove the photo of a group or channel; a user raises `ValueError`.
    #[pyo3(signature = (chat_id))]
    async fn delete_chat_photo(&self, chat_id: i64) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.group_ref(chat_id).await?;
            let photo = tl::enums::InputChatPhoto::Empty;
            if peer_ref.id.kind() == PeerKind::Chat {
                ctx.invoke_updates(&tl::functions::messages::EditChatPhoto {
                    chat_id: peer_ref.into(),
                    photo,
                })
                .await?;
            } else {
                ctx.invoke_updates(&tl::functions::channels::EditPhoto {
                    channel: peer_ref.into(),
                    photo,
                })
                .await?;
            }
            Ok(())
        })
        .await
    }
}
