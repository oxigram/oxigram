use super::*;

#[pymethods]
impl PyClient {
    /// The text of the voice or video note `message_id`, as schema
    /// `transcribed_audio` (`messages.transcribeAudio`).
    async fn transcribe_audio(&self, chat_id: i64, message_id: i32) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let audio = ctx
                .invoke(&tl::functions::messages::TranscribeAudio {
                    peer: peer.into(),
                    msg_id: message_id,
                })
                .await?;
            Ok(transcribed_audio_json(&audio).into())
        })
        .await
    }
}
