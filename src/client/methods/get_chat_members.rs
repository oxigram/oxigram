//! `PyClient::get_chat_members` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// One page of chat members as `{total, members}` JSON. `filter` is a
    /// `ChatMembersFilter` value; `query` narrows the search, banned and
    /// restricted filters. Basic groups have no server-side filtering:
    /// they list every member, paged here.
    #[pyo3(signature = (chat_id, query = String::new(), filter = String::from("search"), offset = 0, limit = 200))]
    async fn get_chat_members(
        &self,
        chat_id: i64,
        query: String,
        filter: String,
        offset: i32,
        limit: i32,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                if peer_ref.id.kind() != PeerKind::Channel {
                    let res = client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = res;
                    let refs = ingest_peers(
                        &session,
                        &peers_full,
                        &wire_peers(&client, full.users.clone(), full.chats),
                    )
                    .await;
                    let tl::enums::ChatFull::Full(chat_full) = full.full_chat else {
                        return Err(err_payload("other", "unexpected ChatFull response"));
                    };
                    let tl::enums::ChatParticipants::Participants(participants) =
                        chat_full.participants
                    else {
                        return Err(err_payload("other", "unexpected participants response"));
                    };
                    // The response does carry the users; members come out
                    // with their `user` filled.
                    let total = participants.participants.len();
                    let members: Vec<Value> = participants
                        .participants
                        .iter()
                        .skip(offset.max(0) as usize)
                        .take(limit.max(0) as usize)
                        .map(|p| chat_member_json(p, &full.users))
                        .collect();
                    return Ok((json!({"total": total, "members": members}), refs));
                }

                use tl::enums::ChannelParticipantsFilter as F;
                let tl_filter = match filter.as_str() {
                    "search" => {
                        F::ChannelParticipantsSearch(tl::types::ChannelParticipantsSearch {
                            q: query,
                        })
                    }
                    // Telegram's "kicked" list holds the banned members, its
                    // "banned" list the restricted ones.
                    "banned" => {
                        F::ChannelParticipantsKicked(tl::types::ChannelParticipantsKicked {
                            q: query,
                        })
                    }
                    "restricted" => {
                        F::ChannelParticipantsBanned(tl::types::ChannelParticipantsBanned {
                            q: query,
                        })
                    }
                    "administrators" => F::ChannelParticipantsAdmins,
                    "bots" => F::ChannelParticipantsBots,
                    "recent" => F::ChannelParticipantsRecent,
                    other => {
                        return Err(err_payload(
                            "config",
                            format!("unknown chat members filter {other:?}"),
                        ))
                    }
                };

                let res = client
                    .invoke(&tl::functions::channels::GetParticipants {
                        channel: peer_ref.into(),
                        filter: tl_filter,
                        offset,
                        limit,
                        hash: 0,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                let (count, participants, users, chats) = match res {
                    tl::enums::channels::ChannelParticipants::Participants(p) => {
                        (p.count, p.participants, p.users, p.chats)
                    }
                    tl::enums::channels::ChannelParticipants::NotModified => {
                        return Err(err_payload("other", "participants not modified"))
                    }
                };
                let refs = ingest_peers(
                    &session,
                    &peers_full,
                    &wire_peers(&client, users.clone(), chats),
                )
                .await;

                let members: Vec<Value> = participants
                    .iter()
                    .map(|p| channel_member_json(p, &users))
                    .collect();
                Ok((json!({"total": count, "members": members}), refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (members, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(members.to_string())
    }
}
