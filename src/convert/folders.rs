//! Chat folders (past Pyrogram 2.0.106): the account's folders and the
//! shareable links that add a folder and its chats to another account.

use grammers_tl_types as tl;
use serde_json::{Value, json};

use super::checklists::text_with_entities;
use super::*;

/// The id of the account itself among a reply's users, if it is there.
fn self_user_id(users: &[tl::enums::User]) -> Option<i64> {
    users.iter().find_map(|user| match user {
        tl::enums::User::User(u) if u.is_self => Some(u.id),
        _ => None,
    })
}

/// The peer an `InputPeer` names; `inputPeerSelf` is the account
/// (`self_id`), unknown without it.
pub(crate) fn input_peer_raw(
    peer: &tl::enums::InputPeer,
    self_id: Option<i64>,
) -> Option<tl::enums::Peer> {
    let user = |user_id| tl::enums::Peer::User(tl::types::PeerUser { user_id });
    let channel = |channel_id| tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id });
    match peer {
        tl::enums::InputPeer::User(p) => Some(user(p.user_id)),
        tl::enums::InputPeer::UserFromMessage(p) => Some(user(p.user_id)),
        tl::enums::InputPeer::Chat(p) => Some(tl::enums::Peer::Chat(tl::types::PeerChat {
            chat_id: p.chat_id,
        })),
        tl::enums::InputPeer::Channel(p) => Some(channel(p.channel_id)),
        tl::enums::InputPeer::ChannelFromMessage(p) => Some(channel(p.channel_id)),
        tl::enums::InputPeer::PeerSelf => self_id.map(user),
        _ => None,
    }
}

/// Every peer the folders name (pinned, included and excluded), once
/// each, to look up with `messages.getPeerDialogs`.
pub(crate) fn folder_input_peers(
    filters: &tl::enums::messages::DialogFilters,
) -> Vec<tl::enums::InputPeer> {
    let tl::enums::messages::DialogFilters::Filters(filters) = filters;
    let mut peers: Vec<tl::enums::InputPeer> = Vec::new();
    for filter in &filters.filters {
        let lists: [&[tl::enums::InputPeer]; 3] = match filter {
            tl::enums::DialogFilter::Filter(f) => {
                [&f.pinned_peers, &f.include_peers, &f.exclude_peers]
            }
            tl::enums::DialogFilter::Chatlist(f) => [&f.pinned_peers, &f.include_peers, &[]],
            tl::enums::DialogFilter::Default => continue,
        };
        for peer in lists.into_iter().flatten() {
            let key = input_peer_raw(peer, None);
            if !peers.iter().any(|seen| input_peer_raw(seen, None) == key) {
                peers.push(peer.clone());
            }
        }
    }
    peers
}

/// One folder as schema `folder`, its chats looked up in `users` and
/// `chats` (stubs when missing); `null` for the "All chats" entry
/// (`dialogFilterDefault`), which only marks that list's position.
fn folder_json(
    filter: &tl::enums::DialogFilter,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let self_id = self_user_id(users);
    let chat_list = |peers: &[tl::enums::InputPeer]| -> Value {
        peers
            .iter()
            .filter_map(|peer| input_peer_raw(peer, self_id))
            .map(|peer| raw_peer_chat_json(&peer, users, chats))
            .collect::<Vec<_>>()
            .into()
    };
    match filter {
        tl::enums::DialogFilter::Filter(f) => {
            let (title, entities) = text_with_entities(&f.title);
            versioned(json!({
                "id": f.id,
                "title": title,
                "entities": entities,
                "emoji": f.emoticon,
                "color": f.color,
                "animate_custom_emoji": !f.title_noanimate,
                "is_shareable": false,
                "has_my_invite_links": false,
                "pinned_chats": chat_list(&f.pinned_peers),
                "included_chats": chat_list(&f.include_peers),
                "excluded_chats": chat_list(&f.exclude_peers),
                "include_contacts": f.contacts,
                "include_non_contacts": f.non_contacts,
                "include_groups": f.groups,
                "include_channels": f.broadcasts,
                "include_bots": f.bots,
                "exclude_muted": f.exclude_muted,
                "exclude_read": f.exclude_read,
                "exclude_archived": f.exclude_archived,
            }))
        }
        tl::enums::DialogFilter::Chatlist(f) => {
            let (title, entities) = text_with_entities(&f.title);
            versioned(json!({
                "id": f.id,
                "title": title,
                "entities": entities,
                "emoji": f.emoticon,
                "color": f.color,
                "animate_custom_emoji": !f.title_noanimate,
                "is_shareable": true,
                "has_my_invite_links": f.has_my_invites,
                "pinned_chats": chat_list(&f.pinned_peers),
                "included_chats": chat_list(&f.include_peers),
                "excluded_chats": [],
            }))
        }
        tl::enums::DialogFilter::Default => Value::Null,
    }
}

/// The account's folders as schema `folders`: whether folder tags show in
/// the chat list, and the folders in their order.
pub(crate) fn folders_json(
    filters: &tl::enums::messages::DialogFilters,
    users: &[tl::enums::User],
    chats: &[tl::enums::Chat],
) -> Value {
    let tl::enums::messages::DialogFilters::Filters(list) = filters;
    json!({
        "tags_enabled": list.tags_enabled,
        "folders": list
            .filters
            .iter()
            .map(|filter| folder_json(filter, users, chats))
            .filter(|folder| !folder.is_null())
            .collect::<Vec<_>>(),
    })
}

/// A shareable folder link as schema `folder_invite_link`, its chats looked
/// up with `chat` (the reply's lists, else the peer cache).
pub(crate) fn folder_invite_link_json(
    invite: &tl::enums::ExportedChatlistInvite,
    chat: &dyn Fn(&tl::enums::Peer) -> Value,
) -> Value {
    let tl::enums::ExportedChatlistInvite::Invite(invite) = invite;
    versioned(json!({
        "invite_link": invite.url,
        "name": invite.title,
        "chats": invite.peers.iter().map(chat).collect::<Vec<_>>(),
    }))
}

/// What a shareable folder link adds, as schema `folder_invite`: the
/// folder's title and chats for a folder the account hasn't added, or its
/// id, the chats still to join and the joined ones for one it has.
pub(crate) fn folder_invite_json(invite: &tl::enums::chatlists::ChatlistInvite) -> Value {
    let chat_list = |peers: &[tl::enums::Peer], users, chats| -> Value {
        peers
            .iter()
            .map(|peer| raw_peer_chat_json(peer, users, chats))
            .collect::<Vec<_>>()
            .into()
    };
    match invite {
        tl::enums::chatlists::ChatlistInvite::Invite(i) => {
            let (title, entities) = text_with_entities(&i.title);
            versioned(json!({
                "folder_id": null,
                "title": title,
                "entities": entities,
                "emoji": i.emoticon,
                "animate_custom_emoji": !i.title_noanimate,
                "chats": chat_list(&i.peers, &i.users, &i.chats),
                "joined_chats": [],
            }))
        }
        tl::enums::chatlists::ChatlistInvite::Already(i) => versioned(json!({
            "folder_id": i.filter_id,
            "title": null,
            "entities": null,
            "emoji": null,
            "animate_custom_emoji": true,
            "chats": chat_list(&i.missing_peers, &i.users, &i.chats),
            "joined_chats": chat_list(&i.already_peers, &i.users, &i.chats),
        })),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn title(text: &str) -> tl::enums::TextWithEntities {
        tl::enums::TextWithEntities::Entities(tl::types::TextWithEntities {
            text: text.into(),
            entities: vec![tl::enums::MessageEntity::Bold(
                tl::types::MessageEntityBold {
                    offset: 0,
                    length: 1,
                },
            )],
        })
    }

    fn me() -> tl::enums::User {
        let mut user = super::super::tests::raw_user(None);
        if let tl::enums::User::User(u) = &mut user {
            u.is_self = true;
            u.id = 42;
            u.first_name = Some("Me".into());
        }
        user
    }

    #[test]
    fn folders_and_their_chats() {
        let filters =
            tl::enums::messages::DialogFilters::Filters(tl::types::messages::DialogFilters {
                tags_enabled: true,
                filters: vec![
                    tl::enums::DialogFilter::Default,
                    tl::enums::DialogFilter::Filter(tl::types::DialogFilter {
                        contacts: true,
                        non_contacts: false,
                        groups: false,
                        broadcasts: true,
                        bots: false,
                        exclude_muted: true,
                        exclude_read: false,
                        exclude_archived: false,
                        title_noanimate: true,
                        id: 2,
                        title: title("Work"),
                        emoticon: Some("💼".into()),
                        color: Some(3),
                        pinned_peers: vec![tl::enums::InputPeer::PeerSelf],
                        include_peers: vec![tl::enums::InputPeer::Channel(
                            tl::types::InputPeerChannel {
                                channel_id: 5,
                                access_hash: 1,
                            },
                        )],
                        exclude_peers: vec![tl::enums::InputPeer::Chat(tl::types::InputPeerChat {
                            chat_id: 7,
                        })],
                    }),
                    tl::enums::DialogFilter::Chatlist(tl::types::DialogFilterChatlist {
                        has_my_invites: true,
                        title_noanimate: false,
                        id: 3,
                        title: title("Shared"),
                        emoticon: None,
                        color: None,
                        pinned_peers: vec![],
                        include_peers: vec![tl::enums::InputPeer::Channel(
                            tl::types::InputPeerChannel {
                                channel_id: 5,
                                access_hash: 1,
                            },
                        )],
                    }),
                ],
            });
        assert_eq!(folder_input_peers(&filters).len(), 3);
        let value = folders_json(&filters, &[me()], &[]);
        assert_eq!(value["tags_enabled"], true);
        let folders = value["folders"].as_array().unwrap();
        assert_eq!(folders.len(), 2);
        let work = &folders[0];
        assert_eq!(
            (
                work["id"].clone(),
                work["title"].clone(),
                work["emoji"].clone()
            ),
            (json!(2), json!("Work"), json!("💼"))
        );
        assert_eq!(work["entities"][0]["type"], "bold");
        assert_eq!(work["animate_custom_emoji"], false);
        assert_eq!(work["pinned_chats"][0]["id"], 42);
        assert_eq!(work["pinned_chats"][0]["first_name"], "Me");
        assert_eq!(work["included_chats"][0]["id"], -1000000000005i64);
        assert_eq!(work["excluded_chats"][0]["id"], -7);
        assert_eq!(work["include_contacts"], true);
        assert_eq!(work["include_channels"], true);
        assert_eq!(work["exclude_muted"], true);
        let shared = &folders[1];
        assert_eq!(shared["is_shareable"], true);
        assert_eq!(shared["has_my_invite_links"], true);
        assert_eq!(shared["excluded_chats"], json!([]));
    }

    #[test]
    fn folder_invites() {
        let channel = tl::enums::Peer::Channel(tl::types::PeerChannel { channel_id: 5 });
        let link = folder_invite_link_json(
            &tl::enums::ExportedChatlistInvite::Invite(tl::types::ExportedChatlistInvite {
                title: "Friends".into(),
                url: "https://t.me/addlist/abc".into(),
                peers: vec![channel.clone()],
            }),
            &|peer| raw_peer_chat_json(peer, &[], &[]),
        );
        assert_eq!(link["invite_link"], "https://t.me/addlist/abc");
        assert_eq!(link["name"], "Friends");
        assert_eq!(link["chats"][0]["id"], -1000000000005i64);

        let new = folder_invite_json(&tl::enums::chatlists::ChatlistInvite::Invite(
            tl::types::chatlists::ChatlistInvite {
                title_noanimate: false,
                title: title("News"),
                emoticon: Some("📰".into()),
                peers: vec![channel.clone()],
                chats: vec![],
                users: vec![],
            },
        ));
        assert!(new["folder_id"].is_null());
        assert_eq!(new["title"], "News");
        assert_eq!(new["chats"][0]["id"], -1000000000005i64);

        let already = folder_invite_json(&tl::enums::chatlists::ChatlistInvite::Already(
            tl::types::chatlists::ChatlistInviteAlready {
                filter_id: 4,
                missing_peers: vec![],
                already_peers: vec![channel],
                chats: vec![],
                users: vec![],
            },
        ));
        assert_eq!(already["folder_id"], 4);
        assert_eq!(already["chats"], json!([]));
        assert_eq!(already["joined_chats"][0]["id"], -1000000000005i64);
    }
}
