//! Peer resolution and ingestion: marked (Bot API) chat ids
//! become full `Peer`s / `PeerRef`s over the raw wire, and every peer list
//! a reply carries is persisted to the session (access hashes) and cached
//! in both `Ctx` maps (refs and full objects) — the `methods/*` senders
//! resolve through here.

use grammers_client::message::Message;
use grammers_client::peer::{Peer, User};
use grammers_session::types::{PeerId, PeerInfo, PeerKind, PeerRef};
// `SqliteSession`'s `cache_peer` — the same call grammers' high-level
// methods make against the session.
use grammers_session::Session as _;
use grammers_tl_types as tl;
use serde_json::{json, Value};

use crate::client::bridge::{err_payload, invocation_payload, peer_id_invalid, CoreResult};
use crate::client::context::Ctx;

impl Ctx {
    /// The ref of a marked chat id: the cache first, then a raw-wire
    /// resolution (whose ingest caches the peer for next time).
    pub(crate) async fn peer_ref(&self, chat_id: i64) -> CoreResult<PeerRef> {
        if let Some(peer_ref) = self.cached_ref(chat_id) {
            return Ok(peer_ref);
        }
        let peer = self.resolve_peer_obj(chat_id).await?;
        let peer_ref = peer_to_ref(&peer, chat_id).await?;
        self.peers.lock().unwrap().insert(chat_id, peer_ref);
        Ok(peer_ref)
    }

    /// The cached ref of a marked chat id, if any.
    pub(crate) fn cached_ref(&self, chat_id: i64) -> Option<PeerRef> {
        self.peers.lock().unwrap().get(&chat_id).copied()
    }

    /// The cached full peer of a marked chat id, if any.
    pub(crate) fn cached_peer(&self, chat_id: i64) -> Option<Peer> {
        self.peers_full.lock().unwrap().get(&chat_id).cloned()
    }

    /// Fetch the full peer a ref points at over the raw wire — the kind
    /// picks the request (`users.getUsers` / `messages.getChats` /
    /// `channels.getChannels`), and every peer the response carries is
    /// ingested on the way. `None` means the response did not include the
    /// peer.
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

        // The response carrying no such peer (never seen, deleted account,
        // …) — which Telegram surfaces as a 400 PEER_ID_INVALID.
        self.resolve_peer_raw(peer_id.to_ambient_ref())
            .await?
            .ok_or_else(peer_id_invalid)
    }

    /// Ingest a raw response's peer lists, wrapped into full `Peer`
    /// objects (metadata included) like grammers' `build_peer_map` does
    /// before handing them to its methods; the wrapped peers come back.
    pub(crate) async fn ingest_wire(
        &self,
        users: Vec<tl::enums::User>,
        chats: Vec<tl::enums::Chat>,
    ) -> Vec<Peer> {
        let peers: Vec<Peer> = users
            .into_iter()
            .map(|user| Peer::User(User::from_raw(&self.client, user)))
            .chain(
                chats
                    .into_iter()
                    .map(|chat| Peer::from_raw(&self.client, chat)),
            )
            .collect();
        self.ingest_peers(&peers).await;
        peers
    }

    /// Ingest response peers exactly like grammers' `build_peer_map` with
    /// `auto_cache_peers` on: every peer carrying an access hash is
    /// persisted into the session (so later sends — and sends after a
    /// restart — can resolve it), while the full object feeds the metadata
    /// cache and its ref the marked-id ref map the send paths read.
    pub(crate) async fn ingest_peers(&self, peers: &[Peer]) {
        for peer in peers {
            // Same gate as `build_peer_map`: only peers carrying an access
            // hash are worth a session write (basic groups never have one).
            let info = PeerInfo::from(peer);
            if info.auth().is_some() {
                let _ = self.session.cache_peer(&info).await;
            }
            if let Ok(Some(peer_ref)) = peer.to_ref().await {
                if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                    self.cache_full_peer(peer);
                    self.peers.lock().unwrap().insert(id, peer_ref);
                }
            }
        }
    }

    /// Ingest every peer that rode along a raw `Updates` reply (send, edit,
    /// ban, promote, pin…) — the part of the response grammers' convenience
    /// builders drop on the floor.
    pub(crate) async fn ingest_updates(&self, updates: &tl::enums::Updates) {
        let (users, chats) = updates_peer_lists(updates);
        self.ingest_wire(users, chats).await;
    }

    /// Cache the peers a received message carries (its chat and its
    /// sender), full objects and refs alike: private-chat replies stay
    /// self-contained (short-sent replies carry no peer list of their own).
    pub(crate) async fn remember_message_peers(&self, message: &Message) {
        for peer in [message.peer(), message.sender()].into_iter().flatten() {
            self.cache_full_peer(peer);
        }
        for peer_ref in [message.peer_ref().await, message.sender_ref().await] {
            if let Ok(Some(peer_ref)) = peer_ref {
                if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                    self.peers.lock().unwrap().insert(id, peer_ref);
                }
            }
        }
    }

    /// Remember a full peer (names included) under its marked id: the
    /// short-sent private-send patch reads this instead of re-resolving,
    /// and every resolution path inserts here so a peer is never fetched
    /// twice.
    fn cache_full_peer(&self, peer: &Peer) {
        if let Some(id) = peer.id().bot_api_dialog_id() {
            self.peers_full.lock().unwrap().insert(id, peer.clone());
        }
    }
}

/// The `PeerRef` of a just-resolved peer (error handling shared by the
/// resolution paths).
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

/// The `resolve_peer` JSON payload: a `PeerRef` described as the fields of
/// the `InputPeer` variant it converts to — the peer kind, its bare id
/// and its access hash (`null` where the InputPeer has none). Pure form,
/// unit-testable; `PeerSelf` only appears for the self-user sentinel,
/// which marked ids never are.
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
        // The self-user sentinel never comes from a marked id (the Python
        // layer maps "me"/"self" to InputPeerSelf before calling into the
        // core); kept for completeness.
        tl::enums::InputPeer::PeerSelf => Ok(json!({
            "v": 1, "type": "self", "id": null, "access_hash": null,
        })),
        _ => Err(err_payload("other", "the peer resolved to no input peer")),
    }
}

/// The `updates`/`updatesCombined` peer lists of a raw `Updates` reply.
fn updates_peer_lists(
    updates: &tl::enums::Updates,
) -> (Vec<tl::enums::User>, Vec<tl::enums::Chat>) {
    match updates {
        tl::enums::Updates::Updates(u) => (u.users.clone(), u.chats.clone()),
        tl::enums::Updates::Combined(u) => (u.users.clone(), u.chats.clone()),
        _ => (Vec::new(), Vec::new()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use grammers_session::types::PeerAuth;

    /// The `resolve_peer` payload: marked ids of every peer kind describe
    /// the `InputPeer` they convert to — the bare id in the Bot API /
    /// Pyrogram dialect (users positive, basic groups negated,
    /// supergroups/channels -100-prefixed) unwrapped to the bare ids the
    /// InputPeer constructors take.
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

    /// The self-user sentinel — `PeerId::self_user()` — describes itself,
    /// and only that: the Python layer needs to map it to `InputPeerSelf`.
    #[test]
    fn input_peer_json_describes_the_self_sentinel() {
        let value = input_peer_json(PeerId::self_user().to_ambient_ref()).unwrap();
        assert_eq!(
            value,
            json!({"v": 1, "type": "self", "id": null, "access_hash": null})
        );
    }
}
