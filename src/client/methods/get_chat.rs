//! `PyClient::get_chat` — one file per pymethod (see `mod.rs`).

use super::*;

/// The photo's DC — Pyrogram's `dc_id` contract: only a chat that has a
/// photo has one (where Telegram stores the current photo, an
/// approximation of the chat's own DC).
fn photo_dc(peer: &Peer) -> Option<i32> {
    match peer {
        Peer::User(user) => user.photo().map(|photo| photo.dc_id),
        Peer::Group(group) => group.photo().map(|photo| photo.dc_id),
        Peer::Channel(channel) => channel.photo().map(|photo| photo.dc_id),
    }
}

/// Pyrogram's invite link: an exported link counts; the
/// public-join-requests placeholder is left unset.
fn invite_link_of(invite: &Option<tl::enums::ExportedChatInvite>) -> Option<&str> {
    match invite {
        Some(tl::enums::ExportedChatInvite::ChatInviteExported(exported)) => Some(&exported.link),
        _ => None,
    }
}

/// The `get_chat` payload: `peer_json`'s chat object with the full-chat
/// fields folded in (Pyrogram's `Chat._parse_full` mapping). Every field
/// is present regardless of peer kind — unset ones as `null`, exactly the
/// unset attributes of Pyrogram's Chat — so the payload shape never
/// varies.
fn with_full_chat_fields(mut chat: Value, fields: Vec<(&'static str, Value)>) -> Value {
    let Value::Object(map) = &mut chat else {
        unreachable!("peer_json builds an object");
    };
    for (key, value) in fields {
        map.insert(key.into(), value);
    }
    chat
}

#[pymethods]
impl PyClient {
    /// Up-to-date chat information as `chat` JSON — the `peer_json` base
    /// fields plus the full-chat ones of Pyrogram's `get_chat`: `bio` for
    /// users; `description`, `members_count`, `invite_link`,
    /// `has_protected_content`, `sticker_set_name`, `can_set_sticker_set`
    /// and `linked_chat` for groups/channels; and `pinned_message_id` (the
    /// Python layer fetches the message itself, exactly Pyrogram's second
    /// `get_messages` call).
    ///
    /// Raw `users.getFullUser` / `messages.getFullChat` /
    /// `channels.getFullChannel` — the same per-peer-kind dispatch
    /// Pyrogram's `get_chat` makes — with the reply's peer lists ingested
    /// (session + metadata caches) and the chat object kept from the wire
    /// instead of being reconstructed, like every other method here.
    async fn get_chat(&self, chat_id: i64) -> PyResult<String> {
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

                match peer_ref.id.kind() {
                    // users.getFullUser — the bio rides the full user.
                    PeerKind::User => {
                        let res = client
                            .invoke(&tl::functions::users::GetFullUser {
                                id: peer_ref.into(),
                            })
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        let tl::enums::users::UserFull::Full(full) = res;
                        let peers = wire_peers(&client, full.users.clone(), full.chats.clone());
                        let refs = ingest_peers(&session, &peers_full, &peers).await;
                        let peer = peers
                            .iter()
                            .find(|peer| peer.id() == peer_ref.id)
                            .cloned()
                            .ok_or_else(|| {
                                err_payload("other", "the full-user reply carried no user chat")
                            })?;
                        let tl::enums::UserFull::Full(full_user) = full.full_user;
                        let chat = with_full_chat_fields(
                            peer_json(&peer),
                            vec![
                                ("dc_id", json!(photo_dc(&peer))),
                                ("bio", json!(full_user.about)),
                                ("description", Value::Null),
                                ("members_count", Value::Null),
                                ("invite_link", Value::Null),
                                ("has_protected_content", Value::Null),
                                ("sticker_set_name", Value::Null),
                                ("can_set_sticker_set", Value::Null),
                                ("linked_chat", Value::Null),
                                ("pinned_message_id", json!(full_user.pinned_msg_id)),
                            ],
                        );
                        Ok((chat, refs))
                    }
                    // messages.getFullChat — basic groups.
                    PeerKind::Chat => {
                        let res = client
                            .invoke(&tl::functions::messages::GetFullChat {
                                chat_id: peer_ref.into(),
                            })
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        let tl::enums::messages::ChatFull::Full(full) = res;
                        let peers = wire_peers(&client, full.users.clone(), full.chats.clone());
                        let refs = ingest_peers(&session, &peers_full, &peers).await;
                        let peer = peers
                            .iter()
                            .find(|peer| peer.id() == peer_ref.id)
                            .cloned()
                            .ok_or_else(|| {
                                err_payload("other", "the full-chat reply carried no chat object")
                            })?;
                        let tl::enums::ChatFull::Full(full_chat) = full.full_chat else {
                            return Err(err_payload("other", "unexpected ChatFull response"));
                        };
                        // The raw chat object carries what the full one
                        // lacks: the noforwards flag and the participant
                        // count the member count falls back to.
                        let raw = full.chats.iter().find(|chat| chat.id() == full_chat.id);
                        let has_protected_content = raw.and_then(|chat| match chat {
                            tl::enums::Chat::Chat(chat) => Some(chat.noforwards),
                            _ => None,
                        });
                        // Pyrogram's member count: the participant list's
                        // length when the full chat carries one, the raw
                        // chat's figure otherwise.
                        let members_count: Option<i64> = match &full_chat.participants {
                            tl::enums::ChatParticipants::Participants(participants) => {
                                Some(participants.participants.len() as i64)
                            }
                            tl::enums::ChatParticipants::Forbidden(_) => {
                                raw.and_then(|chat| match chat {
                                    tl::enums::Chat::Chat(chat) => {
                                        Some(chat.participants_count as i64)
                                    }
                                    _ => None,
                                })
                            }
                        };
                        let description =
                            (!full_chat.about.is_empty()).then(|| full_chat.about.clone());
                        let chat = with_full_chat_fields(
                            peer_json(&peer),
                            vec![
                                ("dc_id", json!(photo_dc(&peer))),
                                ("bio", Value::Null),
                                ("description", json!(description)),
                                ("members_count", json!(members_count)),
                                (
                                    "invite_link",
                                    json!(invite_link_of(&full_chat.exported_invite)),
                                ),
                                ("has_protected_content", json!(has_protected_content)),
                                ("sticker_set_name", Value::Null),
                                ("can_set_sticker_set", Value::Null),
                                ("linked_chat", Value::Null),
                                ("pinned_message_id", json!(full_chat.pinned_msg_id)),
                            ],
                        );
                        Ok((chat, refs))
                    }
                    // channels.getFullChannel — supergroups and broadcast
                    // channels (both are `channel*` constructors).
                    PeerKind::Channel => {
                        let res = client
                            .invoke(&tl::functions::channels::GetFullChannel {
                                channel: peer_ref.into(),
                            })
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        let tl::enums::messages::ChatFull::Full(full) = res;
                        let peers = wire_peers(&client, full.users.clone(), full.chats.clone());
                        let refs = ingest_peers(&session, &peers_full, &peers).await;
                        let peer = peers
                            .iter()
                            .find(|peer| peer.id() == peer_ref.id)
                            .cloned()
                            .ok_or_else(|| {
                                err_payload(
                                    "other",
                                    "the full-channel reply carried no chat object",
                                )
                            })?;
                        let tl::enums::ChatFull::ChannelFull(full_chat) = full.full_chat else {
                            return Err(err_payload("other", "unexpected ChatFull response"));
                        };
                        let has_protected_content = full
                            .chats
                            .iter()
                            .find(|chat| chat.id() == full_chat.id)
                            .and_then(|chat| match chat {
                                tl::enums::Chat::Channel(channel) => Some(channel.noforwards),
                                _ => None,
                            });
                        let description =
                            (!full_chat.about.is_empty()).then(|| full_chat.about.clone());
                        let sticker_set_name = full_chat
                            .stickerset
                            .as_ref()
                            .map(|tl::enums::StickerSet::Set(set)| set.short_name.clone());
                        // The linked discussion group / linked channel, as
                        // a plain chat (no full metadata) — Pyrogram's
                        // `Chat._parse_channel_chat` of the raw object.
                        let linked_chat = full_chat.linked_chat_id.and_then(|linked_id| {
                            peers
                                .iter()
                                .find(|peer| {
                                    peer.id().kind() == PeerKind::Channel
                                        && peer.id().bare_id() == Some(linked_id)
                                })
                                .map(peer_json)
                        });
                        let chat = with_full_chat_fields(
                            peer_json(&peer),
                            vec![
                                ("dc_id", json!(photo_dc(&peer))),
                                ("bio", Value::Null),
                                ("description", json!(description)),
                                ("members_count", json!(full_chat.participants_count)),
                                (
                                    "invite_link",
                                    json!(invite_link_of(&full_chat.exported_invite)),
                                ),
                                ("has_protected_content", json!(has_protected_content)),
                                ("sticker_set_name", json!(sticker_set_name)),
                                ("can_set_sticker_set", json!(full_chat.can_set_stickers)),
                                ("linked_chat", json!(linked_chat)),
                                ("pinned_message_id", json!(full_chat.pinned_msg_id)),
                            ],
                        );
                        Ok((chat, refs))
                    }
                }
            })
            .await
            .map_err(native_task_panic)?;

        let (chat, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(chat.to_string())
    }
}
