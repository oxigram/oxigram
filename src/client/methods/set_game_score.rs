use super::*;

#[pymethods]
impl PyClient {
    /// Set a user's score in the game of a message. Returns the edited game
    /// message as `message` JSON, or `None` when the message was not edited.
    #[pyo3(signature = (user_id, score, chat_id, message_id, force = false, edit_message = true))]
    #[allow(clippy::too_many_arguments)]
    async fn set_game_score(
        &self,
        user_id: i64,
        score: i32,
        chat_id: i64,
        message_id: i32,
        force: bool,
        edit_message: bool,
    ) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let updates = ctx
                .invoke_updates(&tl::functions::messages::SetGameScore {
                    edit_message,
                    force,
                    peer: peer_ref.into(),
                    id: message_id,
                    user_id: user_ref.into(),
                    score,
                })
                .await?;
            Ok(updates_edited_message_json(&updates).map(|message| message.to_string()))
        })
        .await
    }
}
