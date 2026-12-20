use super::*;

#[pymethods]
impl PyClient {
    /// Remove the recent reactions `participant_id` (a user or a chat) put
    /// on the messages of a chat (`messages.deleteParticipantReactions`).
    #[pyo3(signature = (chat_id, participant_id))]
    async fn delete_participant_reactions(
        &self,
        chat_id: i64,
        participant_id: i64,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let participant = ctx.peer_ref(participant_id).await?;
            ctx.invoke(&tl::functions::messages::DeleteParticipantReactions {
                peer: peer.into(),
                participant: participant.into(),
            })
            .await
        })
        .await
    }
}
