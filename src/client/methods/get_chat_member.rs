use super::*;

#[pymethods]
impl PyClient {
    /// One chat member as `chat_member` JSON (status, user, privileges).
    #[pyo3(signature = (chat_id, user_id))]
    async fn get_chat_member(&self, chat_id: i64, user_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;

            match chat_ref.id.kind() {
                PeerKind::Channel => {
                    let res = ctx
                        .client
                        .invoke(&tl::functions::channels::GetParticipant {
                            channel: chat_ref.into(),
                            participant: user_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::channels::ChannelParticipant::Participant(p) = res;
                    let member = channel_member_json(&p.participant, &p.users, &p.chats);
                    ctx.ingest_wire(p.users, p.chats).await;
                    Ok(member.to_string())
                }
                PeerKind::Chat => {
                    let full = ctx
                        .client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: chat_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = full;
                    ctx.ingest_wire(full.users.clone(), full.chats).await;
                    let tl::enums::ChatFull::Full(chat_full) = full.full_chat else {
                        return Err(err_payload("other", "unexpected ChatFull response"));
                    };
                    let tl::enums::ChatParticipants::Participants(participants) =
                        chat_full.participants
                    else {
                        // The participant list is forbidden to us.
                        return Err(rpc_payload_name(400, "USER_NOT_PARTICIPANT", None));
                    };
                    let participant = participants
                        .participants
                        .into_iter()
                        .find(|p| p.user_id() == user_ref.id.bare_id().unwrap_or_default())
                        .ok_or_else(|| rpc_payload_name(400, "USER_NOT_PARTICIPANT", None))?;
                    Ok(chat_member_json(&participant, &full.users).to_string())
                }
                PeerKind::User => Err(peer_id_invalid()),
            }
        })
        .await
    }
}
