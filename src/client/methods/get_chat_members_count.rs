use super::*;

#[pymethods]
impl PyClient {
    /// Number of members in a chat.
    async fn get_chat_members_count(&self, chat_id: i64) -> PyResult<usize> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;

            match peer_ref.id.kind() {
                PeerKind::Channel => {
                    // The full channel carries the count for anyone who can
                    // see the channel; listing participants needs admin
                    // rights in broadcast channels.
                    let tl::enums::messages::ChatFull::Full(full) = ctx
                        .invoke(&tl::functions::channels::GetFullChannel {
                            channel: peer_ref.into(),
                        })
                        .await?;
                    ctx.ingest_wire(full.users, full.chats.clone()).await;
                    Ok(members_count(&full.full_chat, &full.chats))
                }
                PeerKind::Chat => {
                    let tl::enums::messages::ChatFull::Full(full) = ctx
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: peer_ref.into(),
                        })
                        .await?;
                    ctx.ingest_wire(full.users, full.chats.clone()).await;
                    Ok(members_count(&full.full_chat, &full.chats))
                }
                // "user" has no members.
                PeerKind::User => Ok(0),
            }
        })
        .await
    }
}

/// The member count a full-chat reply gives, falling back to the chat
/// object's own count when the full chat leaves it out (a channel that hides
/// it, a basic group whose member list is forbidden to us).
fn members_count(full_chat: &tl::enums::ChatFull, chats: &[tl::enums::Chat]) -> usize {
    let chat_id = match full_chat {
        tl::enums::ChatFull::Full(full) => full.id,
        tl::enums::ChatFull::ChannelFull(full) => full.id,
        tl::enums::ChatFull::CommunityFull(full) => full.id,
    };
    let from_chat = chats
        .iter()
        .find(|chat| chat.id() == chat_id)
        .and_then(|chat| match chat {
            tl::enums::Chat::Chat(chat) => Some(chat.participants_count),
            tl::enums::Chat::Channel(channel) => channel.participants_count,
            _ => None,
        });
    let from_full = match full_chat {
        tl::enums::ChatFull::Full(full) => match &full.participants {
            tl::enums::ChatParticipants::Participants(p) => Some(p.participants.len() as i32),
            tl::enums::ChatParticipants::Forbidden(_) => None,
        },
        tl::enums::ChatFull::ChannelFull(full) => full.participants_count,
        tl::enums::ChatFull::CommunityFull(_) => None,
    };
    from_full.or(from_chat).unwrap_or(0).max(0) as usize
}

#[cfg(test)]
mod tests {
    use super::*;

    fn basic_group(participants_count: i32) -> tl::enums::Chat {
        tl::enums::Chat::Chat(tl::types::Chat {
            creator: false,
            left: false,
            deactivated: false,
            call_active: false,
            call_not_empty: false,
            noforwards: false,
            id: 7,
            title: String::new(),
            photo: tl::enums::ChatPhoto::Empty,
            participants_count,
            date: 0,
            version: 0,
            migrated_to: None,
            admin_rights: None,
            default_banned_rights: None,
        })
    }

    #[test]
    fn forbidden_member_list_falls_back_to_the_chat_count() {
        let full = |participants| {
            tl::enums::ChatFull::Full(tl::types::ChatFull {
                can_set_username: false,
                has_scheduled: false,
                translations_disabled: false,
                has_welcome_messages: false,
                id: 7,
                about: String::new(),
                participants,
                chat_photo: None,
                notify_settings: tl::enums::PeerNotifySettings::Settings(
                    tl::types::PeerNotifySettings {
                        show_previews: None,
                        silent: None,
                        mute_until: None,
                        ios_sound: None,
                        android_sound: None,
                        other_sound: None,
                        stories_muted: None,
                        stories_hide_sender: None,
                        stories_ios_sound: None,
                        stories_android_sound: None,
                        stories_other_sound: None,
                    },
                ),
                exported_invite: None,
                bot_info: None,
                pinned_msg_id: None,
                folder_id: None,
                call: None,
                ttl_period: None,
                groupcall_default_join_as: None,
                theme_emoticon: None,
                requests_pending: None,
                recent_requesters: None,
                available_reactions: None,
                reactions_limit: None,
            })
        };
        let forbidden = full(tl::enums::ChatParticipants::Forbidden(
            tl::types::ChatParticipantsForbidden {
                chat_id: 7,
                self_participant: None,
            },
        ));
        assert_eq!(members_count(&forbidden, &[basic_group(42)]), 42);
        let listed = full(tl::enums::ChatParticipants::Participants(
            tl::types::ChatParticipants {
                chat_id: 7,
                participants: Vec::new(),
                version: 0,
            },
        ));
        assert_eq!(members_count(&listed, &[basic_group(42)]), 0);
    }
}
