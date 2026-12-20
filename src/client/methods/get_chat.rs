use super::*;

/// Pyrogram's `dc_id`: the DC of the chat photo, `None` without a photo.
fn photo_dc(peer: &Peer) -> Option<i32> {
    match peer {
        Peer::User(user) => user.photo().map(|photo| photo.dc_id),
        Peer::Group(group) => group.photo().map(|photo| photo.dc_id),
        Peer::Channel(channel) => channel.photo().map(|photo| photo.dc_id),
        Peer::Community(community) => community.photo().map(|photo| photo.dc_id),
    }
}

/// The exported invite link; the public-join-requests placeholder counts as
/// none.
fn invite_link_of(invite: &Option<tl::enums::ExportedChatInvite>) -> Option<&str> {
    match invite {
        Some(tl::enums::ExportedChatInvite::ChatInviteExported(exported)) => Some(&exported.link),
        _ => None,
    }
}

/// Fold the full-chat fields into `peer_json`'s chat object. Callers pass
/// every field for every peer kind (`null` when unset) so the shape is fixed.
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
    /// Full chat information as schema `chat`: the `peer_json` fields plus
    /// `dc_id`, `bio` (users), `description`, `members_count`,
    /// `invite_link`, `has_protected_content`, `sticker_set_name`,
    /// `can_set_sticker_set`, `linked_chat` (groups/channels) and
    /// `pinned_message_id` (the Python layer fetches that message), and the
    /// Bot API's `ChatFullInfo` fields past Pyrogram 2.0.106
    /// (`src/convert/full_chat.rs`).
    async fn get_chat(&self, chat_id: i64) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            match peer_ref.id.kind() {
                PeerKind::User => {
                    let res = ctx
                        .client
                        .invoke(&tl::functions::users::GetFullUser {
                            id: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::users::UserFull::Full(full) = res;
                    let peers = ctx
                        .ingest_wire(full.users.clone(), full.chats.clone())
                        .await;
                    let peer = peers
                        .iter()
                        .find(|peer| peer.id() == peer_ref.id)
                        .cloned()
                        .ok_or_else(|| {
                            err_payload("other", "the full-user reply carried no user chat")
                        })?;
                    let tl::enums::UserFull::Full(full_user) = full.full_user;
                    let mut fields = vec![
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
                        ("available_reactions", Value::Null),
                    ];
                    let raw_user = full.users.iter().find_map(|user| match user {
                        tl::enums::User::User(user) if user.id == full_user.id => Some(user),
                        _ => None,
                    });
                    fields.extend(user_full_info_fields(
                        &full_user,
                        raw_user,
                        &full.users,
                        &full.chats,
                    ));
                    Ok(with_full_chat_fields(peer_json(&peer), fields).into())
                }
                PeerKind::Chat => {
                    let res = ctx
                        .client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = res;
                    let peers = ctx
                        .ingest_wire(full.users.clone(), full.chats.clone())
                        .await;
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
                    // The raw chat object carries the noforwards flag and
                    // the fallback participant count.
                    let raw = full.chats.iter().find(|chat| chat.id() == full_chat.id);
                    let has_protected_content = raw.and_then(|chat| match chat {
                        tl::enums::Chat::Chat(chat) => Some(chat.noforwards),
                        _ => None,
                    });
                    let members_count: Option<i64> = match &full_chat.participants {
                        tl::enums::ChatParticipants::Participants(participants) => {
                            Some(participants.participants.len() as i64)
                        }
                        tl::enums::ChatParticipants::Forbidden(_) => {
                            raw.and_then(|chat| match chat {
                                tl::enums::Chat::Chat(chat) => Some(chat.participants_count as i64),
                                _ => None,
                            })
                        }
                    };
                    let description =
                        (!full_chat.about.is_empty()).then(|| full_chat.about.clone());
                    let mut fields = vec![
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
                        (
                            "available_reactions",
                            full_chat
                                .available_reactions
                                .as_ref()
                                .map_or(Value::Null, chat_reactions_json),
                        ),
                    ];
                    fields.extend(chat_full_info_fields(&full_chat));
                    Ok(with_full_chat_fields(peer_json(&peer), fields).into())
                }
                PeerKind::Channel => {
                    let res = ctx
                        .client
                        .invoke(&tl::functions::channels::GetFullChannel {
                            channel: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = res;
                    let peers = ctx
                        .ingest_wire(full.users.clone(), full.chats.clone())
                        .await;
                    let peer = peers
                        .iter()
                        .find(|peer| peer.id() == peer_ref.id)
                        .cloned()
                        .ok_or_else(|| {
                            err_payload("other", "the full-channel reply carried no chat object")
                        })?;
                    let tl::enums::ChatFull::ChannelFull(full_chat) = full.full_chat else {
                        return Err(err_payload("other", "unexpected ChatFull response"));
                    };
                    let raw_channel = full
                        .chats
                        .iter()
                        .find(|chat| chat.id() == full_chat.id)
                        .and_then(|chat| match chat {
                            tl::enums::Chat::Channel(channel) => Some(channel),
                            _ => None,
                        });
                    let has_protected_content = raw_channel.map(|channel| channel.noforwards);
                    let description =
                        (!full_chat.about.is_empty()).then(|| full_chat.about.clone());
                    let sticker_set_name = full_chat
                        .stickerset
                        .as_ref()
                        .map(|tl::enums::StickerSet::Set(set)| set.short_name.clone());
                    // The linked discussion group or channel, as a plain chat.
                    let linked_chat = full_chat.linked_chat_id.and_then(|linked_id| {
                        peers
                            .iter()
                            .find(|peer| {
                                peer.id().kind() == PeerKind::Channel
                                    && peer.id().bare_id() == Some(linked_id)
                            })
                            .map(peer_json)
                    });
                    let mut fields = vec![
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
                        (
                            "available_reactions",
                            full_chat
                                .available_reactions
                                .as_ref()
                                .map_or(Value::Null, chat_reactions_json),
                        ),
                    ];
                    fields.extend(channel_full_info_fields(
                        &full_chat,
                        raw_channel,
                        &full.users,
                        &full.chats,
                    ));
                    Ok(with_full_chat_fields(peer_json(&peer), fields).into())
                }
            }
        })
        .await
    }
}
