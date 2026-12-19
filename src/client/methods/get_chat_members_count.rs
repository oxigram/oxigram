//! `PyClient::get_chat_members_count` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Number of members in a chat.
    ///
    /// Raw `channels.getParticipants` (the count comes with the response
    /// regardless of the page size) / `messages.getFullChat` for basic
    /// groups — the same figures grammers' `iter_participants().total()`
    /// reports, fetched with a one-item page instead of two hundred.
    async fn get_chat_members_count(&self, chat_id: i64) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            match peer_ref.id.kind() {
                PeerKind::Channel => {
                    let res = ctx
                        .client
                        .invoke(&tl::functions::channels::GetParticipants {
                            channel: peer_ref.into(),
                            filter: tl::enums::ChannelParticipantsFilter::ChannelParticipantsRecent,
                            offset: 0,
                            limit: 1,
                            hash: 0,
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    match res {
                        tl::enums::channels::ChannelParticipants::Participants(p) => {
                            ctx.ingest_wire(p.users, p.chats).await;
                            Ok(p.count as usize)
                        }
                        tl::enums::channels::ChannelParticipants::NotModified => {
                            Err(err_payload("other", "participants not modified"))
                        }
                    }
                }
                PeerKind::Chat => {
                    let full = ctx
                        .client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = full;
                    ctx.ingest_wire(full.users, full.chats).await;
                    let tl::enums::ChatFull::Full(chat_full) = full.full_chat else {
                        return Err(err_payload("other", "unexpected ChatFull response"));
                    };
                    Ok(match chat_full.participants {
                        tl::enums::ChatParticipants::Participants(p) => p.participants.len(),
                        tl::enums::ChatParticipants::Forbidden(p) => {
                            usize::from(p.self_participant.is_some())
                        }
                    })
                }
                // "user" has no members.
                PeerKind::User => Ok(0),
            }
        })
        .await
    }
}
