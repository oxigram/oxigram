use super::*;

#[pymethods]
impl PyClient {
    /// The high scores around a user's in the game of a message, as a JSON
    /// array of `{"user", "score", "position"}`.
    #[pyo3(signature = (user_id, chat_id, message_id))]
    async fn get_game_high_scores(
        &self,
        user_id: i64,
        chat_id: i64,
        message_id: i32,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let tl::enums::messages::HighScores::Scores(reply) = ctx
                .invoke(&tl::functions::messages::GetGameHighScores {
                    peer: peer_ref.into(),
                    id: message_id,
                    user_id: user_ref.into(),
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            let scores: Vec<Value> = reply
                .scores
                .iter()
                .map(|tl::enums::HighScore::Score(score)| {
                    let user = reply
                        .users
                        .iter()
                        .find(|user| user.id() == score.user_id)
                        .map(|user| user_json(&User::from_raw(&ctx.client, user.clone())))
                        .unwrap_or_else(|| json!({"id": score.user_id}));
                    json!({"user": user, "score": score.score, "position": score.pos})
                })
                .collect();
            Ok(Value::from(scores).to_string())
        })
        .await
    }
}
