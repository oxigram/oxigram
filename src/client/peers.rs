//! Peer resolution and caching: marked (Bot API) chat ids become `Peer`s
//! and `PeerRef`s, and the peers a reply carries are saved to the session
//! and both `Ctx` caches.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_session::Session as _;
use grammers_session::types::{PeerId, PeerInfo, PeerKind, PeerRef};
use grammers_tl_types as tl;
use serde_json::{Value, json};

use crate::client::bridge::{CoreResult, err_payload, invocation_payload, peer_id_invalid};
use crate::client::context::Ctx;

impl Ctx {
    /// The ref of a marked chat id: from the cache, else from the session
    /// file (as Pyrogram's `resolve_peer` reads its storage), else resolved
    /// (and cached) over the wire.
    pub(crate) async fn peer_ref(&self, chat_id: i64) -> CoreResult<PeerRef> {
        if let Some(peer_ref) = self.known_ref(chat_id).await {
            return Ok(peer_ref);
        }
        let peer = self.resolve_peer_obj(chat_id).await?;
        let peer_ref = peer_to_ref(&peer, chat_id).await?;
        self.peers.lock().unwrap().insert(chat_id, peer_ref);
        Ok(peer_ref)
    }

    /// The ref of a marked chat id from the cache, else from the session
    /// file (cached on the way), without going over the wire.
    pub(crate) async fn known_ref(&self, chat_id: i64) -> Option<PeerRef> {
        if let Some(peer_ref) = self.cached_ref(chat_id) {
            return Some(peer_ref);
        }
        let peer_id = PeerId::from_bot_api_dialog_id(chat_id)?;
        let peer_ref = self.session.peer_ref(peer_id).await.ok().flatten()?;
        self.peers.lock().unwrap().insert(chat_id, peer_ref);
        Some(peer_ref)
    }

    /// The cached ref of a marked chat id, if any.
    pub(crate) fn cached_ref(&self, chat_id: i64) -> Option<PeerRef> {
        self.peers.lock().unwrap().get(&chat_id).copied()
    }

    /// The cached full peer of a marked chat id, if any.
    pub(crate) fn cached_peer(&self, chat_id: i64) -> Option<Peer> {
        self.peers_full.lock().unwrap().get(&chat_id).cloned()
    }

    /// Fetch the full peer a ref points at, caching every peer in the
    /// reply. `None` if the reply does not include it.
    pub(crate) async fn resolve_peer_raw(&self, peer_ref: PeerRef) -> CoreResult<Option<Peer>> {
        let client = &self.client;
        let (users, chats) = match peer_ref.id.kind() {
            PeerKind::User => (
                client
                    .invoke(&tl::functions::users::GetUsers {
                        id: vec![peer_ref.into()],
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?,
                Vec::new(),
            ),
            PeerKind::Chat => (
                Vec::new(),
                match client
                    .invoke(&tl::functions::messages::GetChats {
                        id: vec![peer_ref.into()],
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?
                {
                    tl::enums::messages::Chats::Chats(chats) => chats.chats,
                    tl::enums::messages::Chats::Slice(slice) => slice.chats,
                },
            ),
            PeerKind::Channel => (
                Vec::new(),
                match client
                    .invoke(&tl::functions::channels::GetChannels {
                        id: vec![peer_ref.into()],
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?
                {
                    tl::enums::messages::Chats::Chats(chats) => chats.chats,
                    tl::enums::messages::Chats::Slice(slice) => slice.chats,
                },
            ),
        };

        let peers = self.ingest_wire(users, chats).await;
        Ok(peers.into_iter().find(|peer| peer.id() == peer_ref.id))
    }

    /// Resolve an unknown marked (Bot API) chat id into a full `Peer`.
    pub(crate) async fn resolve_peer_obj(&self, chat_id: i64) -> CoreResult<Peer> {
        let peer_id = PeerId::from_bot_api_dialog_id(chat_id)
            .ok_or_else(|| err_payload("config", format!("invalid chat id: {chat_id}")))?;

        self.resolve_peer_raw(peer_id.to_ambient_ref())
            .await?
            .ok_or_else(peer_id_invalid)
    }

    /// Cache a reply's user and chat lists and return them as `Peer`s.
    pub(crate) async fn ingest_wire(
        &self,
        users: Vec<tl::enums::User>,
        chats: Vec<tl::enums::Chat>,
    ) -> Vec<Peer> {
        let peers: Vec<Peer> = users
            .iter()
            .cloned()
            .map(|user| Peer::User(User::from_raw(&self.client, user)))
            .chain(
                chats
                    .iter()
                    .cloned()
                    .map(|chat| Peer::from_raw(&self.client, chat)),
            )
            .collect();
        // Pyrogram's rows and grammers' views of the same peers, written
        // together.
        self.session
            .record_peers(&users, &chats, &persisted_infos(&peers));
        self.remember_refs(&peers).await;
        peers
    }

    /// Cache peers in both `Ctx` maps, and persist those with an access
    /// hash to the session so they still resolve after a restart.
    pub(crate) async fn ingest_peers(&self, peers: &[Peer]) {
        self.session.record_peers(&[], &[], &persisted_infos(peers));
        self.remember_refs(peers).await;
    }

    /// Cache the peers that have a ref in both `Ctx` maps.
    async fn remember_refs(&self, peers: &[Peer]) {
        for peer in peers {
            if let Ok(Some(peer_ref)) = peer.to_ref().await
                && let Some(id) = peer_ref.id.bot_api_dialog_id()
            {
                self.cache_full_peer(peer);
                self.peers.lock().unwrap().insert(id, peer_ref);
            }
        }
    }

    /// Cache the peers of an `Updates` reply.
    pub(crate) async fn ingest_updates(&self, updates: &tl::enums::Updates) {
        let (users, chats) = updates_peer_lists(updates);
        self.ingest_wire(users, chats).await;
    }

    /// Cache a received message's chat and sender, objects and refs.
    pub(crate) async fn remember_message_peers(&self, message: &Message) {
        for peer in [message.peer(), message.sender()].into_iter().flatten() {
            self.cache_full_peer(peer);
        }
        for peer_ref in [message.peer_ref().await, message.sender_ref().await] {
            if let Ok(Some(peer_ref)) = peer_ref
                && let Some(id) = peer_ref.id.bot_api_dialog_id()
            {
                self.peers.lock().unwrap().insert(id, peer_ref);
            }
        }
    }

    /// Cache the peers an update arrived with, objects and refs, in memory
    /// (the update pump records them in the session).
    pub(crate) async fn remember_peers(&self, peers: &[Peer]) {
        for peer in peers {
            self.cache_full_peer(peer);
            if let Ok(Some(peer_ref)) = peer.to_ref().await
                && let Some(id) = peer_ref.id.bot_api_dialog_id()
            {
                self.peers.lock().unwrap().insert(id, peer_ref);
            }
        }
    }

    /// Remember a full peer under its marked id.
    fn cache_full_peer(&self, peer: &Peer) {
        if let Some(id) = peer.id().bot_api_dialog_id() {
            self.peers_full.lock().unwrap().insert(id, peer.clone());
        }
    }
}

/// The `PeerRef` of a just-resolved peer.
async fn peer_to_ref(peer: &Peer, chat_id: i64) -> CoreResult<PeerRef> {
    peer.to_ref()
        .await
        .map_err(|e| err_payload("session", e.to_string()))?
        .ok_or_else(|| {
            err_payload(
                "dropped",
                format!(
                    "no cached access hash for chat {chat_id}; it must be seen in an update first"
                ),
            )
        })
}

/// The `resolve_peer` payload: the kind, bare id and access hash (`null`
/// for basic groups) of the `InputPeer` a `PeerRef` converts to.
pub(crate) fn input_peer_json(peer_ref: PeerRef) -> Result<Value, Value> {
    match tl::enums::InputPeer::from(peer_ref) {
        tl::enums::InputPeer::User(peer) => Ok(json!({
            "v": 1, "type": "user",
            "id": peer.user_id, "access_hash": peer.access_hash,
        })),
        tl::enums::InputPeer::Chat(peer) => Ok(json!({
            "v": 1, "type": "chat", "id": peer.chat_id, "access_hash": null,
        })),
        tl::enums::InputPeer::Channel(peer) => Ok(json!({
            "v": 1, "type": "channel",
            "id": peer.channel_id, "access_hash": peer.access_hash,
        })),
        // Marked ids never produce this; the Python layer handles "me".
        tl::enums::InputPeer::PeerSelf => Ok(json!({
            "v": 1, "type": "self", "id": null, "access_hash": null,
        })),
        _ => Err(err_payload("other", "the peer resolved to no input peer")),
    }
}

/// The `updates`/`updatesCombined` peer lists of a raw `Updates` reply.
pub(crate) fn updates_peer_lists(
    updates: &tl::enums::Updates,
) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
    match updates {
        tl::enums::Updates::Updates(u) => (u.users.clone(), u.chats.clone()),
        tl::enums::Updates::Combined(u) => (u.users.clone(), u.chats.clone()),
        _ => (Vec::new(), Vec::new()),
    }
}

/// The peer lists of a raw reply as the Python `raw` layer serialized them
/// (each a boxed `User` or `Chat`, constructor id first). An object the
/// bundled schema cannot read (a newer layer's constructor) is skipped.
pub(crate) fn decode_peer_lists(
    users: &[Vec<u8>],
    chats: &[Vec<u8>],
) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
    fn decode<T: tl::Deserializable>(items: &[Vec<u8>]) -> Vec<T> {
        items
            .iter()
            .filter_map(|bytes| T::from_bytes(bytes).ok())
            .collect()
    }
    (decode(users), decode(chats))
}

/// The session's view of the `peers` that carry an access hash.
fn persisted_infos(peers: &[Peer]) -> Vec<PeerInfo> {
    peers
        .iter()
        .map(PeerInfo::from)
        .filter(|info| info.auth().is_some())
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use grammers_session::types::PeerAuth;

    fn unhex(text: &str) -> Vec<u8> {
        (0..text.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&text[i..i + 2], 16).unwrap())
            .collect()
    }

    /// What `raw.types.User(id=42, access_hash=7, first_name="Ann")`,
    /// `raw.types.Channel(id=1001, access_hash=9, …)` and
    /// `raw.types.Chat(id=55, …)` write on the Python side decodes here;
    /// bytes no constructor matches are dropped.
    #[test]
    fn decode_peer_lists_reads_what_python_raw_writes() {
        let user = unhex("83ccb8b103000000000000002a00000000000000070000000000000003416e6e");
        let channel = unhex(
            "4052d17a0020000000000000e9030000000000000900000000000000044e6577730000001c01c13700000000",
        );
        let chat = unhex(
            "56f2cb410000000037000000000000000547726f757000001c01c137020000000000000001000000",
        );
        let unknown = unhex("efbeadde");

        let (users, chats) = decode_peer_lists(&[user, unknown.clone()], &[channel, chat, unknown]);
        let [tl::enums::User::User(user)] = users.as_slice() else {
            panic!("expected one user, got {users:?}");
        };
        assert_eq!((user.id, user.access_hash), (42, Some(7)));
        assert_eq!(user.first_name.as_deref(), Some("Ann"));
        let [
            tl::enums::Chat::Channel(channel),
            tl::enums::Chat::Chat(group),
        ] = chats.as_slice()
        else {
            panic!("expected a channel and a group, got {chats:?}");
        };
        assert_eq!((channel.id, channel.access_hash), (1001, Some(9)));
        assert_eq!(group.id, 55);
    }

    /// Marked ids of every peer kind unwrap to the bare ids `InputPeer`s take.
    #[test]
    fn input_peer_json_describes_every_peer_kind() {
        // user: marked id is the bare id
        let user = PeerId::from_bot_api_dialog_id(123456).unwrap();
        let value = input_peer_json(PeerRef {
            id: user,
            auth: PeerAuth::from_hash(0x4B4C5),
        })
        .unwrap();
        assert_eq!(
            value,
            json!({"v": 1, "type": "user", "id": 123456, "access_hash": 0x4B4C5})
        );

        // basic group: -456 -> bare chat id 456, no access hash
        let chat = PeerId::from_bot_api_dialog_id(-456).unwrap();
        let value = input_peer_json(chat.to_ambient_ref()).unwrap();
        assert_eq!(
            value,
            json!({"v": 1, "type": "chat", "id": 456, "access_hash": null})
        );

        // supergroup/channel: -1000000001234 -> bare channel id 1234
        // (channel dialog ids sit at or below -1000000000001; anything
        // nearer zero is a basic group, even when it starts with -100)
        let channel = PeerId::from_bot_api_dialog_id(-1000000001234).unwrap();
        let value = input_peer_json(PeerRef {
            id: channel,
            auth: PeerAuth::from_hash(77),
        })
        .unwrap();
        assert_eq!(
            value,
            json!({"v": 1, "type": "channel", "id": 1234, "access_hash": 77})
        );
    }

    /// `PeerId::self_user()` is reported as "self".
    #[test]
    fn input_peer_json_describes_the_self_sentinel() {
        let value = input_peer_json(PeerId::self_user().to_ambient_ref()).unwrap();
        assert_eq!(
            value,
            json!({"v": 1, "type": "self", "id": null, "access_hash": null})
        );
    }
}
