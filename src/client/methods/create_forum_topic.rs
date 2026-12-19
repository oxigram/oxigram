use super::*;

#[pymethods]
impl PyClient {
    /// Create a topic in a forum; the reply's `forum_topic_created`
    /// service message as schema `message` JSON (`None` if the reply
    /// carried none).
    #[pyo3(signature = (chat_id, name, icon_color = None, icon_custom_emoji_id = None))]
    async fn create_forum_topic(
        &self,
        chat_id: i64,
        name: String,
        icon_color: Option<i32>,
        icon_custom_emoji_id: Option<i64>,
    ) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let updates = ctx
                .invoke_updates(&tl::functions::messages::CreateForumTopic {
                    title_missing: false,
                    peer: peer_ref.into(),
                    title: name,
                    icon_color,
                    icon_emoji_id: icon_custom_emoji_id,
                    random_id: generate_random_id(),
                    send_as: None,
                })
                .await?;
            Ok(first_new_message_json(&updates).map(|message| message.to_string()))
        })
        .await
    }
}
