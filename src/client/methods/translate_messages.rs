use super::*;

#[pymethods]
impl PyClient {
    /// The texts of messages `message_ids` translated to
    /// `to_language_code`, in the style `tone` when given, as a list of
    /// schema `translated_text` in the same order (`messages.translateText`).
    #[pyo3(signature = (chat_id, message_ids, to_language_code, tone = None))]
    async fn translate_messages(
        &self,
        chat_id: i64,
        message_ids: Vec<i32>,
        to_language_code: String,
        tone: Option<String>,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let result = ctx
                .invoke(&tl::functions::messages::TranslateText {
                    peer: Some(peer.into()),
                    id: Some(message_ids),
                    text: None,
                    to_lang: to_language_code,
                    tone,
                })
                .await?;
            Ok(translated_texts_json(&result).into())
        })
        .await
    }
}
