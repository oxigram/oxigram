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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: Result<usize, Value> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                match peer_ref.id.kind() {
                    PeerKind::Channel => {
                        let res = client
                            .invoke(&tl::functions::channels::GetParticipants {
                                channel: peer_ref.into(),
                                filter:
                                    tl::enums::ChannelParticipantsFilter::ChannelParticipantsRecent,
                                offset: 0,
                                limit: 1,
                                hash: 0,
                            })
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        match res {
                            tl::enums::channels::ChannelParticipants::Participants(p) => {
                                let _ = ingest_peers(
                                    &session,
                                    &peers_full,
                                    &wire_peers(&client, p.users, p.chats),
                                )
                                .await;
                                Ok(p.count as usize)
                            }
                            tl::enums::channels::ChannelParticipants::NotModified => {
                                Err(err_payload("other", "participants not modified"))
                            }
                        }
                    }
                    PeerKind::Chat => {
                        let full = client
                            .invoke(&tl::functions::messages::GetFullChat {
                                chat_id: peer_ref.into(),
                            })
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        let tl::enums::messages::ChatFull::Full(full) = full;
                        let _ = ingest_peers(
                            &session,
                            &peers_full,
                            &wire_peers(&client, full.users, full.chats),
                        )
                        .await;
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
            .map_err(native_task_panic)?;

        result.map_err(to_py_err)
    }
}
