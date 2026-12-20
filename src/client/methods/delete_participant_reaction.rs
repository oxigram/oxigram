use super::*;

#[pymethods]
impl PyClient {
    /// Remove the reaction `participant_id` (a user or a chat) put on a
    /// message (`messages.deleteParticipantReaction`).
    #[pyo3(signature = (chat_id, message_id, participant_id))]
    async fn delete_participant_reaction(
        &self,
        chat_id: i64,
        message_id: i32,
        participant_id: i64,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let peer = ctx.peer_ref(chat_id).await?;
            let participant = ctx.peer_ref(participant_id).await?;
            ctx.invoke_updates(&tl::functions::messages::DeleteParticipantReaction {
                peer: peer.into(),
                msg_id: message_id,
                participant: participant.into(),
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
