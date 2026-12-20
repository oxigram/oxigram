use super::*;

#[pymethods]
impl PyClient {
    /// Set the tag (rank) of a regular member of a group or supergroup, or
    /// remove it with an empty `rank` (`messages.editChatParticipantRank`).
    #[pyo3(signature = (chat_id, user_id, rank))]
    async fn edit_chat_participant_rank(
        &self,
        chat_id: i64,
        user_id: i64,
        rank: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let participant = ctx.peer_ref(user_id).await?;
            ctx.invoke_updates(&tl::functions::messages::EditChatParticipantRank {
                peer: peer.into(),
                participant: participant.into(),
                rank,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
