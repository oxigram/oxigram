use super::*;

#[pymethods]
impl PyClient {
    /// Rename, re-icon, close, reopen, hide or unhide a forum topic; the
    /// fields left `None` stay as they are.
    #[pyo3(signature = (chat_id, topic_id, name = None, icon_custom_emoji_id = None, closed = None, hidden = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_forum_topic(
        &self,
        chat_id: i64,
        topic_id: i32,
        name: Option<String>,
        icon_custom_emoji_id: Option<i64>,
        closed: Option<bool>,
        hidden: Option<bool>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            ctx.invoke_updates(&tl::functions::messages::EditForumTopic {
                peer: peer_ref.into(),
                topic_id,
                title: name,
                icon_emoji_id: icon_custom_emoji_id,
                closed,
                hidden,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
