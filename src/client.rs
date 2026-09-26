//! `PyClient` — the PyO3 surface of the oxigram core (DESIGN.md §2.3).
//!
//! Threading contract:
//! * every method is blocking and may be called from any thread;
//! * the GIL is detached (`py.detach`) for the entire duration of the call;
//! * results cross the boundary as JSON text or primitives only;
//! * errors surface as `OxigramError` carrying a JSON payload which the Python
//!   layer maps onto the Pyrogram error hierarchy (`oxigram/errors.py`).

use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, AtomicI64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{SystemTime, UNIX_EPOCH};

use grammers_client::client::{Client, UpdateStream, UpdatesConfiguration};
use grammers_client::message::{InputMessage, Message};
use grammers_client::parsers::{parse_html_message, parse_markdown_message};
use grammers_client::peer::{Peer, User};
use grammers_client::sender::{SenderPool, SenderPoolFatHandle};
use grammers_client::update::{Article, Update};
use grammers_client::InvocationError;
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerId, PeerInfo, PeerKind, PeerRef};
use grammers_session::updates::UpdatesLike;
// `SqliteSession`'s trait methods (`peer`, `cache_peer`) — the same calls
// grammers' high-level methods make against the session.
use grammers_session::Session as _;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::{json, Value};
use tokio::sync::{mpsc, oneshot};

use crate::convert::{
    channel_member_json, chat_json_stub, chat_member_json, edited_message_json, peer_json,
    sent_message_json, update_json, user_json,
};
use crate::file_id::unpack_photo_file_id;
use crate::runtime::runtime;
use crate::OxigramError;

/// (marked chat id, peer ref) pairs collected from calls to extend the cache.
type PeerRefs = Vec<(i64, PeerRef)>;

/// Native work result with the JSON error payload channel (`to_py_err` maps it).
type CoreResult<T> = Result<T, Value>;

// ---------------------------------------------------------------------------
// Error payloads

pub(crate) fn err_payload(kind: &str, message: impl Into<String>) -> Value {
    json!({"kind": kind, "message": message.into()})
}

fn rpc_payload(rpc: &grammers_client::sender::RpcError) -> Value {
    json!({
        "kind": "rpc",
        "message": format!("Telegram says: [{} {}]", rpc.code, rpc.name),
        "code": rpc.code,
        "name": rpc.name.to_string(),
        "value": rpc.value,
    })
}

fn invocation_payload(error: &InvocationError) -> Value {
    match error {
        InvocationError::Rpc(rpc) => rpc_payload(rpc),
        InvocationError::Dropped => err_payload("dropped", "connection was closed"),
        InvocationError::Io(e) => err_payload("io", e.to_string()),
        InvocationError::Transport(e) => err_payload("transport", e.to_string()),
        InvocationError::Deserialize(e) => err_payload("deserialize", e.to_string()),
        InvocationError::Session(e) => err_payload("session", e.to_string()),
        InvocationError::InvalidDc => err_payload("invalid_dc", "unknown datacenter"),
        _ => err_payload("other", error.to_string()),
    }
}

pub(crate) fn to_py_err(payload: Value) -> PyErr {
    PyErr::new::<OxigramError, String>(payload.to_string())
}

fn config_err(message: impl Into<String>) -> PyErr {
    to_py_err(err_payload("config", message))
}

// ---------------------------------------------------------------------------
// Peer resolution helpers

/// Telegram's PEER_ID_INVALID, raised when an id cannot be resolved to a peer
/// (never seen, deleted account, wrong prefix…).
fn peer_id_invalid() -> Value {
    rpc_payload_name(400, "PEER_ID_INVALID", None)
}

/// An RPC error payload built from parts (rather than a grammers `RpcError`).
fn rpc_payload_name(code: i32, name: &str, value: Option<Value>) -> Value {
    let mut payload = json!({
        "kind": "rpc",
        "message": format!("Telegram says: [{code} {name}]"),
        "code": code,
        "name": name,
    });
    if let Some(value) = value {
        payload["value"] = value;
    }
    payload
}

/// Fetch the full peer a ref points at over the raw wire — the kind picks
/// the request (`users.getUsers` / `messages.getChats` /
/// `channels.getChannels`), and every peer the response carries is ingested
/// on the way. `None` means the response did not include the peer.
async fn resolve_peer_raw(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    peer_ref: PeerRef,
) -> Result<Option<Peer>, Value> {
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

    let peers = wire_peers(client, users, chats);
    let found = peers.iter().find(|peer| peer.id() == peer_ref.id).cloned();
    ingest_peers(session, peers_full, &peers).await;
    Ok(found)
}

/// Resolve an unknown marked (Bot API) chat id into a full `Peer`.
async fn resolve_peer_obj(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_id: i64,
) -> Result<Peer, Value> {
    let peer_id = PeerId::from_bot_api_dialog_id(chat_id)
        .ok_or_else(|| err_payload("config", format!("invalid chat id: {chat_id}")))?;

    // The response carrying no such peer (never seen, deleted account, …)
    // — which Telegram surfaces as a 400 PEER_ID_INVALID.
    resolve_peer_raw(client, session, peers_full, peer_id.to_ambient_ref())
        .await?
        .ok_or_else(peer_id_invalid)
}

/// Build the raw inline keyboard for direct `invoke` calls from the JSON
/// form the Python layer sends — the same wire format grammers'
/// `Button`s produce (data buttons are `keyboardButtonCallback`, url buttons
/// are `keyboardButtonUrl`).
fn raw_reply_markup_from_json(markup: Option<&str>) -> Option<tl::enums::ReplyMarkup> {
    let value: Value = serde_json::from_str(markup?).ok()?;
    let rows = value.as_array()?;

    let mut tl_rows: Vec<tl::enums::KeyboardButtonRow> = Vec::with_capacity(rows.len());
    for row in rows {
        let row = row.as_array()?;
        let mut buttons = Vec::with_capacity(row.len());
        for button in row {
            let text = button.get("text").and_then(Value::as_str)?;
            let data = button.get("callback_data").and_then(Value::as_str);
            let url = button.get("url").and_then(Value::as_str);
            buttons.push(match (data, url) {
                (Some(data), _) => {
                    tl::enums::KeyboardButton::Callback(tl::types::KeyboardButtonCallback {
                        requires_password: false,
                        style: None,
                        text: text.to_string(),
                        data: data.as_bytes().to_vec(),
                    })
                }
                (_, Some(url)) => tl::enums::KeyboardButton::Url(tl::types::KeyboardButtonUrl {
                    style: None,
                    text: text.to_string(),
                    url: url.to_string(),
                }),
                (None, None) => return None,
            });
        }
        tl_rows.push(tl::enums::KeyboardButtonRow::Row(
            tl::types::KeyboardButtonRow { buttons },
        ));
    }

    Some(tl::enums::ReplyMarkup::ReplyInlineMarkup(
        tl::types::ReplyInlineMarkup { rows: tl_rows },
    ))
}

/// Generate a "random" id for a message send, the same way grammers does:
/// a nanosecond timestamp seeds an atomic counter, which then increments.
fn generate_random_id() -> i64 {
    // This atomic isn't for anything critical, just to generate unique IDs
    // without locks; Telegram only needs ids unique within this session.
    static LAST_ID: AtomicI64 = AtomicI64::new(0);

    while LAST_ID.load(Ordering::SeqCst) == 0 {
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("system time is before epoch")
            .as_nanos() as i64;

        if LAST_ID
            .compare_exchange(0, now, Ordering::SeqCst, Ordering::SeqCst)
            .is_err()
        {
            std::thread::yield_now();
        }
    }

    LAST_ID.fetch_add(1, Ordering::SeqCst)
}

/// A plain reply (to a message id), the same shape grammers' `InputMessage`
/// replies serialize to.
fn input_reply_to(reply_to_msg_id: i32) -> tl::enums::InputReplyTo {
    tl::enums::InputReplyTo::Message(tl::types::InputReplyToMessage {
        reply_to_msg_id,
        top_msg_id: None,
        reply_to_peer_id: None,
        quote_text: None,
        quote_entities: None,
        quote_offset: None,
        monoforum_peer_id: None,
        todo_item_id: None,
        poll_option: None,
    })
}

/// The parsing `InputMessage::markdown`/`html` would apply; plain text needs
/// no entities (grammers passes `None` too).
fn parse_text(parse_mode: &str, text: &str) -> (String, Vec<tl::enums::MessageEntity>) {
    match parse_mode {
        "html" => parse_html_message(text),
        "none" => (text.to_string(), Vec::new()),
        _ => parse_markdown_message(text),
    }
}

/// Private-chat sends — text and media alike — reply with
/// `updateShortSentMessage`, which carries no peer list. Bots edit and reply
/// through the returned message's chat, so fill it from the full-peer cache
/// (the user a private reply goes to has typically just been seen in the very
/// update that triggered it; resolutions feed the cache too). Only a
/// never-seen peer pays one resolve; group sends echo the full `Updates`
/// with users/chats and are unaffected.
async fn patch_short_sent_chat(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_id: i64,
    message_value: &mut Value,
) {
    if !message_value["chat"].is_null() {
        return;
    }
    // Read and drop the lock before any await: the resolve below may take
    // arbitrarily long.
    let cached_full = peers_full.lock().unwrap().get(&chat_id).cloned();
    let chat = match cached_full {
        Some(peer) => peer_json(&peer),
        None => match resolve_peer_obj(client, session, peers_full, chat_id).await {
            // The resolve's ingest already cached the full peer; nothing
            // more to keep.
            Ok(peer) => peer_json(&peer),
            Err(_) => chat_json_stub(chat_id, "private"),
        },
    };
    message_value["chat"] = chat;
}

/// The `inputMediaUploadedPhoto` for a to-be-uploaded photo — grammers'
/// `upload_stream` does the multipart mechanics (chunking, md5, parallel
/// parts for big files), and its `bool` replies carry nothing schema-visible.
/// RPC faults surface wrapped in `io::Error`s; the original error keeps its
/// classification when it survives inside.
async fn uploaded_photo(
    client: &Client,
    data: Vec<u8>,
    name: String,
    spoiler: bool,
    ttl_seconds: Option<i32>,
) -> Result<tl::enums::InputMedia, Value> {
    let size = data.len();
    let mut stream = data.as_slice();
    let uploaded = client
        .upload_stream(&mut stream, size, name)
        .await
        .map_err(|e| {
            e.get_ref()
                .and_then(|inner| inner.downcast_ref::<InvocationError>())
                .map(invocation_payload)
                .unwrap_or_else(|| err_payload("io", e.to_string()))
        })?;
    Ok(tl::enums::InputMedia::UploadedPhoto(
        tl::types::InputMediaUploadedPhoto {
            spoiler,
            live_photo: false,
            file: uploaded.raw,
            stickers: None,
            ttl_seconds,
            video: None,
        },
    ))
}

/// Fix up mention-name entities the same way grammers' high-level
/// send/edit does (`parse_mention_entities`): the parsers can only emit a
/// bare user id, but the wire wants the session's access hash bound to it.
/// `None` means "no entities at all" — the wire's way of saying plain text.
async fn resolve_mention_entities(
    session: &SqliteSession,
    entities: Vec<tl::enums::MessageEntity>,
) -> Option<Vec<tl::enums::MessageEntity>> {
    if entities.is_empty() {
        return None;
    }

    if entities
        .iter()
        .any(|e| matches!(e, tl::enums::MessageEntity::MentionName(_)))
    {
        let mut entities = entities;
        for entity in entities.iter_mut() {
            if let tl::enums::MessageEntity::MentionName(mention) = entity {
                *entity = tl::enums::MessageEntity::InputMessageEntityMentionName(
                    tl::types::InputMessageEntityMentionName {
                        offset: mention.offset,
                        length: mention.length,
                        user_id: tl::enums::InputUser::User(tl::types::InputUser {
                            user_id: mention.user_id,
                            access_hash: session
                                .peer(PeerId::user_unchecked(mention.user_id))
                                .await
                                .ok()
                                .flatten()
                                .and_then(|peer| peer.auth())
                                .unwrap_or_default()
                                .hash(),
                        }),
                    },
                );
            }
        }
        return Some(entities);
    }

    Some(entities)
}

/// Wrap the peer lists a raw response carried into full `Peer` objects
/// (metadata included), like grammers' `build_peer_map` does before handing
/// them to its methods.
fn wire_peers(
    client: &Client,
    users: Vec<tl::enums::User>,
    chats: Vec<tl::enums::Chat>,
) -> Vec<Peer> {
    users
        .into_iter()
        .map(|user| Peer::User(User::from_raw(client, user)))
        .chain(chats.into_iter().map(|chat| Peer::from_raw(client, chat)))
        .collect()
}

/// Ingest response peers exactly like grammers' `build_peer_map` with
/// `auto_cache_peers` on: every peer carrying an access hash is persisted
/// into the session (so later sends — and sends after a restart — can
/// resolve it), while the full object feeds the metadata cache and the
/// marked-id ref map the send paths read.
async fn ingest_peers(
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    peers: &[Peer],
) -> PeerRefs {
    let mut refs: PeerRefs = Vec::with_capacity(peers.len());
    for peer in peers {
        // Same gate as `build_peer_map`: only peers carrying an access
        // hash are worth a session write (basic groups never have one).
        let info = PeerInfo::from(peer);
        if info.auth().is_some() {
            let _ = session.cache_peer(&info).await;
        }
        if let Ok(Some(peer_ref)) = peer.to_ref().await {
            if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                cache_full_peer(peers_full, peer);
                refs.push((id, peer_ref));
            }
        }
    }
    refs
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

/// Ingest every peer that rode along a raw `Updates` reply (send, edit,
/// ban, promote, pin…) — the part of the response grammers' convenience
/// builders drop on the floor.
async fn ingest_updates(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    updates: &tl::enums::Updates,
) -> PeerRefs {
    let (users, chats) = updates_peer_lists(updates);
    let peers = wire_peers(client, users, chats);
    ingest_peers(session, peers_full, &peers).await
}

/// Banned rights with everything allowed — the base grammers' builder starts
/// from (taking a permission away means setting its flag to `true`).
fn all_allowed_banned_rights() -> tl::types::ChatBannedRights {
    tl::types::ChatBannedRights {
        view_messages: false,
        send_messages: false,
        send_media: false,
        send_stickers: false,
        send_gifs: false,
        send_games: false,
        send_inline: false,
        embed_links: false,
        send_polls: false,
        change_info: false,
        invite_users: false,
        pin_messages: false,
        manage_topics: false,
        send_photos: false,
        send_videos: false,
        send_roundvideos: false,
        send_audios: false,
        send_voices: false,
        send_docs: false,
        send_plain: false,
        edit_rank: false,
        send_reactions: false,
        until_date: 0,
    }
}

/// Apply banned rights over the raw wire — `channels.editBanned` for
/// supergroups/channels, `messages.deleteChatUser` (a kick) for basic
/// groups with a full ban, the same calls grammers' `set_banned_rights`
/// builder makes — but with the `Updates` reply's peers ingested instead
/// of dropped on the floor.
async fn edit_banned_raw(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatBannedRights,
) -> Result<PeerRefs, Value> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = client
                .invoke(&tl::functions::channels::EditBanned {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                    banned_rights: tl::enums::ChatBannedRights::Rights(rights),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            Ok(ingest_updates(client, session, peers_full, &updates).await)
        }
        PeerKind::Chat => {
            if rights.view_messages {
                let updates = client
                    .invoke(&tl::functions::messages::DeleteChatUser {
                        chat_id: chat_ref.into(),
                        user_id: user_ref.into(),
                        revoke_history: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(ingest_updates(client, session, peers_full, &updates).await)
            } else {
                // Basic groups only support banning, exactly like grammers'
                // builder reports.
                Err(rpc_payload_name(400, "CHAT_INVALID", None))
            }
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}

/// Promote/demote over the raw wire — `channels.editAdmin` for
/// supergroups/channels, `messages.editChatAdmin` for basic groups — with
/// the `Updates` reply's peers ingested. `rank` is grammers' empty-badge
/// default.
async fn edit_admin_raw(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_ref: PeerRef,
    user_ref: PeerRef,
    rights: tl::types::ChatAdminRights,
) -> Result<PeerRefs, Value> {
    match chat_ref.id.kind() {
        PeerKind::Channel => {
            let updates = client
                .invoke(&tl::functions::channels::EditAdmin {
                    channel: chat_ref.into(),
                    user_id: user_ref.into(),
                    admin_rights: tl::enums::ChatAdminRights::Rights(rights),
                    rank: Some(String::new()),
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            Ok(ingest_updates(client, session, peers_full, &updates).await)
        }
        PeerKind::Chat => {
            // Same promotion test as grammers' builder: any right granted
            // makes the member an admin.
            let promote = rights.anonymous
                || rights.change_info
                || rights.post_messages
                || rights.edit_messages
                || rights.delete_messages
                || rights.ban_users
                || rights.invite_users
                || rights.pin_messages
                || rights.add_admins
                || rights.manage_call;
            let _ = client
                .invoke(&tl::functions::messages::EditChatAdmin {
                    chat_id: chat_ref.into(),
                    user_id: user_ref.into(),
                    is_admin: promote,
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            // `messages.editChatAdmin` returns a bare `Bool` — no peer lists
            // ride along.
            Ok(Vec::new())
        }
        PeerKind::User => Err(peer_id_invalid()),
    }
}

/// Collect peer refs worth caching from a message (its chat and its sender).
async fn collect_refs(message: &Message) -> PeerRefs {
    let mut refs: PeerRefs = Vec::new();
    if let Ok(Some(peer_ref)) = message.peer_ref().await {
        if let Some(id) = peer_ref.id.bot_api_dialog_id() {
            refs.push((id, peer_ref));
        }
    }
    if let Ok(Some(peer_ref)) = message.sender_ref().await {
        if let Some(id) = peer_ref.id.bot_api_dialog_id() {
            refs.push((id, peer_ref));
        }
    }
    refs
}

/// Remember a full peer (names included) under its marked id: the
/// short-sent private-send patch reads this instead of re-resolving, and
/// every resolution path inserts here so a peer is never fetched twice.
fn cache_full_peer(cache: &Mutex<HashMap<i64, Peer>>, peer: &Peer) {
    if let Some(id) = peer.id().bot_api_dialog_id() {
        cache.lock().unwrap().insert(id, peer.clone());
    }
}

/// The `PeerRef` of a just-resolved peer (error handling shared by the
/// resolution paths).
async fn peer_to_ref(peer: &Peer, chat_id: i64) -> Result<PeerRef, Value> {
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

/// Resolve a peer we have never seen from its marked (Bot API) id.
async fn resolve_ref(
    client: &Client,
    session: &SqliteSession,
    peers_full: &Mutex<HashMap<i64, Peer>>,
    chat_id: i64,
) -> Result<PeerRef, Value> {
    peer_to_ref(
        &resolve_peer_obj(client, session, peers_full, chat_id).await?,
        chat_id,
    )
    .await
}

// ---------------------------------------------------------------------------
// PyClient

#[pyclass]
pub struct PyClient {
    api_hash: String,
    client: Client,
    /// The sqlite session behind the pool — raw invocations need it to
    /// persist peers the wire returns (`cache_peer`) and to resolve
    /// mention-name entities, the two side-jobs grammers' high-level
    /// methods used to do for us.
    session: Arc<SqliteSession>,
    handle: SenderPoolFatHandle,
    /// marked chat id -> peer ref (access hash), filled from updates and sends.
    peers: Mutex<HashMap<i64, PeerRef>>,
    /// marked chat id -> full peer object (names included), filled from
    /// updates and resolutions. Private-chat sends reply with
    /// `updateShortSentMessage`, which carries no peer list, so the returned
    /// message's chat is filled from here — without it every private send
    /// would cost an extra resolve round trip.
    peers_full: Arc<Mutex<HashMap<i64, Peer>>>,
    /// update receiver from the sender pool, consumed by `start_updates`.
    updates_rx: Mutex<Option<mpsc::UnboundedReceiver<UpdatesLike>>>,
    /// the grammers update stream once pumping has started.
    stream: Mutex<Option<UpdateStream>>,
    /// per-call cancellation sender while `next_update` is in flight.
    cancel_slot: Mutex<Option<oneshot::Sender<()>>>,
    stopped: AtomicBool,
}

impl PyClient {
    fn cached(&self, chat_id: i64) -> Option<PeerRef> {
        self.peers.lock().unwrap().get(&chat_id).copied()
    }

    fn cache_extend(&self, refs: PeerRefs) {
        let mut peers = self.peers.lock().unwrap();
        for (id, peer_ref) in refs {
            peers.insert(id, peer_ref);
        }
    }

    fn take_stream(&self, context: &str) -> Result<UpdateStream, PyErr> {
        self.stream
            .lock()
            .unwrap()
            .take()
            .ok_or_else(|| config_err(context))
    }

    fn put_stream(&self, stream: UpdateStream) {
        *self.stream.lock().unwrap() = Some(stream);
    }
}

#[pymethods]
impl PyClient {
    /// Open the session file, start the connection pool and connect to Telegram.
    #[new]
    #[pyo3(signature = (api_id, api_hash, session_path))]
    fn new(api_id: i32, api_hash: String, session_path: String) -> PyResult<Self> {
        if api_id <= 0 {
            return Err(config_err("api_id must be a positive integer"));
        }

        let (client, session, handle, updates_rx) = runtime().block_on(async {
            let session = match SqliteSession::open(&session_path).await {
                Ok(session) => Arc::new(session),
                Err(e) => {
                    return Err(config_err(format!(
                        "failed to open session file {session_path:?}: {e}"
                    )))
                }
            };

            let SenderPool {
                runner,
                updates,
                handle,
            } = SenderPool::new(Arc::clone(&session), api_id);

            let client = Client::new(handle.clone());
            // Drive the pool on the shared runtime; it lives until quit().
            tokio::spawn(runner.run());

            Ok((client, session, handle, updates))
        })?;

        Ok(Self {
            api_hash,
            client,
            session,
            handle,
            peers: Mutex::new(HashMap::new()),
            peers_full: Arc::new(Mutex::new(HashMap::new())),
            updates_rx: Mutex::new(Some(updates_rx)),
            stream: Mutex::new(None),
            cancel_slot: Mutex::new(None),
            stopped: AtomicBool::new(false),
        })
    }

    /// True if the session's auth key has a signed-in account bound.
    ///
    /// Kept on grammers' method: it is a `updates.getState` probe whose
    /// reply (`updates.State`) is *intentionally* discarded — the update
    /// stream owns that state and seeds it from `bot_sign_in` — so there is
    /// no wire data to keep here.
    fn is_authorized(&self, py: Python<'_>) -> PyResult<bool> {
        let client = self.client.clone();
        let result: Result<bool, Value> = py.detach(|| {
            runtime().block_on(async {
                client
                    .is_authorized()
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
        });
        result.map_err(to_py_err)
    }

    /// Sign in as a bot. Returns the bot user JSON, or None if already signed in.
    ///
    /// Kept on grammers' method: `auth.importBotAuthorization`'s lifecycle
    /// side-work (DC migration on 303, caching the self user into the
    /// session with `is_self`, seeding the update state) is the whole point
    /// of `bot_sign_in` — the wire reply (`auth.Authorization`) carries
    /// nothing beyond the user it already hands back.
    fn sign_in_bot(&self, py: Python<'_>, token: String) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let api_hash = self.api_hash.clone();
        let peers_full = Arc::clone(&self.peers_full);
        let result: CoreResult<Option<(Value, PeerRefs)>> = py.detach(move || {
            runtime().block_on(async move {
                if !client
                    .is_authorized()
                    .await
                    .map_err(|e| invocation_payload(&e))?
                {
                    let user = client
                        .bot_sign_in(&token, &api_hash)
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let refs =
                        ingest_peers(&session, &peers_full, &[Peer::User(user.clone())]).await;

                    Ok(Some((user_json(&user), refs)))
                } else {
                    Ok(None)
                }
            })
        });

        match result.map_err(to_py_err)? {
            Some((me, refs)) => {
                self.cache_extend(refs);
                Ok(Some(me.to_string()))
            }
            None => Ok(None),
        }
    }

    /// Begin pumping updates. `catch_up` also processes updates received while offline.
    ///
    /// Kept on grammers' `UpdateStream`: it is the update machinery itself
    /// (gap resolution, ordering, pts state) and it ingests every update's
    /// peer lists into the session on the way — nothing it receives is
    /// dropped before `next_update` sees it.
    fn start_updates(&self, py: Python<'_>, catch_up: bool) -> PyResult<()> {
        let client = self.client.clone();
        let updates_rx = self
            .updates_rx
            .lock()
            .unwrap()
            .take()
            .ok_or_else(|| config_err("updates were already started for this client"))?;

        let result: Result<UpdateStream, Value> = py.detach(move || {
            runtime().block_on(async move {
                client
                    .stream_updates(
                        updates_rx,
                        UpdatesConfiguration {
                            catch_up,
                            update_queue_limit: Some(100),
                        },
                    )
                    .await
                    .map_err(|e| err_payload("session", e.to_string()))
            })
        });

        let stream = result.map_err(to_py_err)?;
        *self.stream.lock().unwrap() = Some(stream);
        Ok(())
    }

    /// Block until the next update arrives.
    /// Returns its JSON envelope, or None once `stop()` has been called.
    fn next_update(&self, py: Python<'_>) -> PyResult<Option<String>> {
        let mut stream = self.take_stream("start_updates() must be called before next_update()")?;
        let (tx, rx) = oneshot::channel();

        {
            let mut slot = self.cancel_slot.lock().unwrap();
            if self.stopped.load(Ordering::SeqCst) {
                self.put_stream(stream);
                return Ok(None);
            }
            *slot = Some(tx);
        }

        let peers_full = Arc::clone(&self.peers_full);
        let result: CoreResult<(Option<Value>, PeerRefs)> = py.detach(|| {
            runtime().block_on(async {
                tokio::select! {
                    _ = rx => Ok((None, Vec::new())),
                    outcome = async {
                        match stream.next().await {
                            Ok(update) => {
                                let refs = match &update {
                                    Update::NewMessage(message) | Update::MessageEdited(message) => {
                                        // Full chat + sender peers ride along
                                        // with every message update; keeping
                                        // them makes private-chat replies
                                        // self-contained (short-sent replies
                                        // carry no peer list of their own).
                                        for peer in [message.peer(), message.sender()].into_iter().flatten() {
                                            cache_full_peer(&peers_full, peer);
                                        }
                                        collect_refs(message).await
                                    }
                                    _ => Vec::new(),
                                };
                                Ok((Some(update_json(&update)), refs))
                            }
                            Err(e) => Err(invocation_payload(&e)),
                        }
                    } => outcome,
                }
            })
        });

        self.put_stream(stream);
        let (value, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(value.map(|v| v.to_string()))
    }

    /// User JSON for the logged-in account.
    ///
    /// Raw `users.getUsers` with `inputUserSelf` — the same request
    /// grammers' `get_me` makes — with the full wire user kept.
    fn get_me(&self, py: Python<'_>) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async {
                let users = client
                    .invoke(&tl::functions::users::GetUsers {
                        id: vec![tl::enums::InputUser::UserSelf],
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let raw = users
                    .into_iter()
                    .next()
                    .ok_or_else(|| err_payload("other", "users.getUsers returned no self user"))?;
                let user = User::from_raw(&client, raw);

                // The self peer makes sends to "me" (Saved Messages)
                // self-contained too.
                let refs = ingest_peers(&session, &peers_full, &[Peer::User(user.clone())]).await;
                Ok((user_json(&user), refs))
            })
        });

        let (me, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(me.to_string())
    }

    /// Send a text message; `parse_mode` is "markdown" | "html" | "none";
    /// `reply_markup_json` is the serialized inline keyboard, if any.
    ///
    /// Goes straight to the raw `messages.sendMessage` — same parsing as
    /// before, plus the mention-entity fix-up grammers' high-level send
    /// applies — so the whole reply envelope is kept: the peer lists are
    /// ingested (session + metadata caches) and the message JSON is built
    /// from what the wire echoed instead of grammers' reconstructed
    /// `Message`.
    #[pyo3(signature = (chat_id, text, parse_mode = "markdown", reply_to_message_id = None, link_preview = true, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    fn send_message(
        &self,
        py: Python<'_>,
        chat_id: i64,
        text: String,
        parse_mode: &str,
        reply_to_message_id: Option<i32>,
        link_preview: bool,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        // Never-seen peer: resolving the full object once
                        // yields the ref to send with *and* caches the chat
                        // metadata the short-sent patch below may need (the
                        // ingest inside the resolve did it) — no second
                        // fetch.
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                // Same parsing `InputMessage::markdown`/`html` would apply;
                // plain text needs no entities (grammers passes `None` too).
                let (text, entities) = parse_text(parse_mode, &text);
                let entities = resolve_mention_entities(&session, entities).await;

                let random_id = generate_random_id();
                let updates = client
                    .invoke(&tl::functions::messages::SendMessage {
                        no_webpage: !link_preview,
                        silent: false,
                        background: false,
                        clear_draft: false,
                        peer: peer_ref.into(),
                        reply_to: reply_to_message_id.map(input_reply_to),
                        message: text.clone(),
                        random_id,
                        reply_markup,
                        entities,
                        schedule_date: None,
                        schedule_repeat_period: None,
                        send_as: None,
                        noforwards: false,
                        update_stickersets_order: false,
                        invert_media: false,
                        quick_reply_shortcut: None,
                        effect: None,
                        allow_paid_floodskip: false,
                        allow_paid_stars: None,
                        suggested_post: None,
                        rich_message: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // Everything the reply carried: peers ingested, message
                // built from the echo (short-sent private sends carry no
                // peer list — the patch below fills the chat).
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;
                let mut message_value = sent_message_json(
                    &updates,
                    chat_id,
                    &text,
                    reply_to_message_id,
                    random_id,
                    false,
                );

                // Private-chat sends come back as `updateShortSentMessage`,
                // which carries no peer list — fill the chat from the
                // full-peer caches.
                patch_short_sent_chat(&client, &session, &peers_full, chat_id, &mut message_value)
                    .await;

                Ok((message_value, refs))
            })
        });

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }

    /// Send a photo; `photo` is one of Pyrogram's four input kinds — a
    /// local file path, raw bytes (uploaded under `file_name`), an HTTP(S)
    /// URL (fetched by Telegram), or an existing photo `file_id` — resolved
    /// in exactly Pyrogram's order (existing file, then URL, then file_id).
    /// Returns the sent message JSON (schema `message`), photo media included.
    ///
    /// Same raw-wire policy as `send_message`: only the upload mechanics go
    /// through grammers' `upload_stream` (chunking, md5, parallel big-file
    /// parts — its replies are bare bools, nothing schema-visible is
    /// dropped); the send itself is a raw `messages.sendMedia`, so the
    /// reply envelope's peer lists are ingested and the message JSON is
    /// built from what the wire echoed.
    #[pyo3(signature = (chat_id, photo, file_name = None, caption = "", parse_mode = "markdown", has_spoiler = false, ttl_seconds = None, disable_notification = false, reply_to_message_id = None, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    fn send_photo(
        &self,
        py: Python<'_>,
        chat_id: i64,
        photo: &Bound<'_, PyAny>,
        file_name: Option<String>,
        caption: &str,
        parse_mode: &str,
        has_spoiler: bool,
        ttl_seconds: Option<i32>,
        disable_notification: bool,
        reply_to_message_id: Option<i32>,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let caption = caption.to_string();
        // Pyrogram's photo resolution, in its order: a path that exists on
        // disk is uploaded (read inside the detach below), an HTTP(S) URL is
        // fetched by Telegram, and any other string is a file_id; bytes are
        // uploaded as-is.
        enum PhotoInput {
            File(String),
            Url(String),
            FileId(String),
            Bytes(Vec<u8>),
        }

        let input = if let Ok(text) = photo.extract::<String>() {
            if std::path::Path::new(&text).is_file() {
                PhotoInput::File(text)
            } else if text.starts_with("http://") || text.starts_with("https://") {
                PhotoInput::Url(text)
            } else {
                PhotoInput::FileId(text)
            }
        } else if let Ok(data) = photo.extract::<Vec<u8>>() {
            PhotoInput::Bytes(data)
        } else {
            return Err(config_err(
                "photo must be a local path, raw bytes, an HTTP(S) URL or a photo file_id",
            ));
        };

        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        // Never-seen peer: resolving the full object once
                        // yields the ref to send with *and* caches the chat
                        // metadata the short-sent patch below may need (the
                        // ingest inside the resolve did it) — no second
                        // fetch.
                        let peer =
                            resolve_peer_obj(&client, &session, &peers_full, chat_id).await?;
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                let media = match input {
                    PhotoInput::File(path) => {
                        let path = std::path::PathBuf::from(path);
                        let data = std::fs::read(&path).map_err(|e| {
                            err_payload(
                                "io",
                                format!("failed to read photo {}: {e}", path.display()),
                            )
                        })?;
                        // Pyrogram uploads under the local file's name —
                        // Telegram checks the extension to accept it as a photo.
                        let name = path
                            .file_name()
                            .map(|n| n.to_string_lossy().into_owned())
                            .unwrap_or_else(|| "photo.jpg".to_string());
                        uploaded_photo(&client, data, name, has_spoiler, ttl_seconds).await?
                    }
                    PhotoInput::Bytes(data) => {
                        let name = file_name.unwrap_or_else(|| "photo.jpg".to_string());
                        uploaded_photo(&client, data, name, has_spoiler, ttl_seconds).await?
                    }
                    // Telegram fetches the image itself; the echo carries the
                    // photo it produced.
                    PhotoInput::Url(url) => {
                        tl::enums::InputMedia::PhotoExternal(tl::types::InputMediaPhotoExternal {
                            spoiler: has_spoiler,
                            url,
                            ttl_seconds,
                        })
                    }
                    // The stateless re-send: the packed file_id carries the
                    // photo's identity (id, access hash, reference).
                    PhotoInput::FileId(file_id) => {
                        let (id, access_hash, file_reference) = unpack_photo_file_id(&file_id)?;
                        tl::enums::InputMedia::Photo(tl::types::InputMediaPhoto {
                            spoiler: has_spoiler,
                            live_photo: false,
                            id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                                id,
                                access_hash,
                                file_reference,
                            }),
                            ttl_seconds,
                            video: None,
                        })
                    }
                };

                // Same caption parsing as `send_message` runs on its text.
                let (caption, entities) = parse_text(parse_mode, &caption);
                let entities = resolve_mention_entities(&session, entities).await;

                let random_id = generate_random_id();
                let updates = client
                    .invoke(&tl::functions::messages::SendMedia {
                        silent: disable_notification,
                        background: false,
                        clear_draft: false,
                        noforwards: false,
                        update_stickersets_order: false,
                        invert_media: false,
                        allow_paid_floodskip: false,
                        peer: peer_ref.into(),
                        reply_to: reply_to_message_id.map(input_reply_to),
                        media,
                        message: caption.clone(),
                        random_id,
                        reply_markup,
                        entities,
                        schedule_date: None,
                        schedule_repeat_period: None,
                        send_as: None,
                        quick_reply_shortcut: None,
                        effect: None,
                        allow_paid_stars: None,
                        suggested_post: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // Everything the reply carried: peers ingested, message
                // built from the echo (short-sent private sends carry no
                // peer list — the patch fills the chat).
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;
                let mut message_value = sent_message_json(
                    &updates,
                    chat_id,
                    &caption,
                    reply_to_message_id,
                    random_id,
                    true,
                );
                patch_short_sent_chat(&client, &session, &peers_full, chat_id, &mut message_value)
                    .await;

                Ok((message_value, refs))
            })
        });

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }

    /// Edit the text of an existing message; returns the edited message JSON
    /// (schema `message`).
    ///
    /// Goes straight to the raw `messages.editMessage` — using the public
    /// parsers `InputMessage::markdown`/`html` run — so the reply, which
    /// carries the edited message, is not discarded on the way (grammers'
    /// convenience method returns nothing).
    #[pyo3(signature = (chat_id, message_id, text, parse_mode = "markdown", link_preview = true, reply_markup_json = None))]
    #[allow(clippy::too_many_arguments)]
    fn edit_message_text(
        &self,
        py: Python<'_>,
        chat_id: i64,
        message_id: i32,
        text: String,
        parse_mode: &str,
        link_preview: bool,
        reply_markup_json: Option<String>,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                // Same parsing `InputMessage::markdown`/`html` would apply;
                // plain text needs no entities (grammers passes `None` too).
                let (text, entities) = parse_text(parse_mode, &text);
                let entities = resolve_mention_entities(&session, entities).await;

                let updates = client
                    .invoke(&tl::functions::messages::EditMessage {
                        no_webpage: !link_preview,
                        invert_media: false,
                        peer: peer_ref.into(),
                        id: message_id,
                        message: Some(text.clone()),
                        media: None,
                        reply_markup,
                        entities,
                        schedule_date: None,
                        schedule_repeat_period: None,
                        quick_reply_shortcut_id: None,
                        rich_message: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // The reply's peer lists ride along with the edited message;
                // ingest them so nothing the wire returned is lost.
                let refs = ingest_updates(&client, &session, &peers_full, &updates).await;

                Ok((
                    edited_message_json(&updates, chat_id, message_id, &text),
                    refs,
                ))
            })
        });

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }

    /// Delete messages; returns the number actually deleted.
    ///
    /// Raw `messages.deleteMessages` / `channels.deleteMessages` — the same
    /// calls grammers makes, but without the convenience layer in between.
    #[pyo3(signature = (chat_id, message_ids))]
    fn delete_messages(
        &self,
        py: Python<'_>,
        chat_id: i64,
        message_ids: Vec<i32>,
    ) -> PyResult<usize> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: CoreResult<usize> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                // The wire returns `affectedMessages` (a pts pair); the number
                // of messages actually deleted is the pts_count, exactly what
                // grammers reports back.
                let affected = if peer_ref.id.kind() == PeerKind::Channel {
                    client
                        .invoke(&tl::functions::channels::DeleteMessages {
                            channel: peer_ref.into(),
                            id: message_ids.clone(),
                        })
                        .await
                } else {
                    client
                        .invoke(&tl::functions::messages::DeleteMessages {
                            revoke: true,
                            id: message_ids.clone(),
                        })
                        .await
                }
                .map_err(|e| invocation_payload(&e))?;

                let tl::enums::messages::AffectedMessages::Messages(affected) = affected;
                Ok(affected.pts_count as usize)
            })
        });

        result.map_err(to_py_err)
    }

    /// Fetch one or more users by marked id; returns a JSON array of `user`.
    fn get_users(&self, py: Python<'_>, user_ids: Vec<i64>) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached: Vec<Option<PeerRef>> = user_ids.iter().map(|id| self.cached(*id)).collect();

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let mut users = Vec::with_capacity(user_ids.len());
                for (id, cached) in user_ids.iter().zip(cached) {
                    let peer_ref = match cached {
                        Some(peer_ref) => peer_ref,
                        None => PeerId::from_bot_api_dialog_id(*id)
                            .ok_or_else(|| err_payload("config", format!("invalid user id: {id}")))?
                            .to_ambient_ref(),
                    };
                    let peer = resolve_peer_raw(&client, &session, &peers_full, peer_ref)
                        .await?
                        .ok_or_else(peer_id_invalid)?;
                    users.push(match peer {
                        Peer::User(user) => user_json(&user),
                        _ => Value::Null,
                    });
                }
                Ok(Value::Array(users))
            })
        });

        result.map_err(to_py_err).map(|v| v.to_string())
    }

    /// Answer an inline callback button press.
    #[pyo3(signature = (query_id, text = None, show_alert = false, url = None, cache_time = 0))]
    fn answer_callback_query(
        &self,
        py: Python<'_>,
        query_id: i64,
        text: Option<String>,
        show_alert: bool,
        url: Option<String>,
        cache_time: i64,
    ) -> PyResult<()> {
        let client = self.client.clone();

        py.detach(move || {
            runtime().block_on(async move {
                client
                    .invoke(&tl::functions::messages::SetBotCallbackAnswer {
                        alert: show_alert,
                        query_id,
                        message: text,
                        url,
                        cache_time: cache_time as i32,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
        })
        .map_err(to_py_err)
    }

    /// Answer an inline query with a list of article results (JSON):
    /// `[{"title", "description"?, "message_text", "parse_mode"?}]`.
    #[pyo3(signature = (
        query_id,
        results_json,
        cache_time = 5,
        is_personal = false,
        next_offset = None,
        switch_pm_text = None,
        switch_pm_param = None
    ))]
    #[allow(clippy::too_many_arguments)]
    fn answer_inline_query(
        &self,
        py: Python<'_>,
        query_id: i64,
        results_json: String,
        cache_time: i64,
        is_personal: bool,
        next_offset: Option<String>,
        switch_pm_text: Option<String>,
        switch_pm_param: Option<String>,
    ) -> PyResult<()> {
        let client = self.client.clone();

        py.detach(move || {
            runtime().block_on(async move {
                let items: Vec<Value> = serde_json::from_str(&results_json)
                    .map_err(|e| err_payload("config", format!("invalid inline results: {e}")))?;

                let mut results = Vec::with_capacity(items.len());
                for item in items {
                    let title = item.get("title").and_then(Value::as_str).unwrap_or("");
                    let text = item
                        .get("message_text")
                        .and_then(Value::as_str)
                        .unwrap_or("");
                    let parse_mode = item
                        .get("parse_mode")
                        .and_then(Value::as_str)
                        .unwrap_or("none");
                    let input = match parse_mode {
                        "html" => InputMessage::new().html(text),
                        "markdown" => InputMessage::new().markdown(text),
                        _ => InputMessage::new().text(text),
                    };
                    let mut article = Article::new(title, input);
                    if let Some(description) = item.get("description").and_then(Value::as_str) {
                        article = article.description(description);
                    }
                    results.push(tl::enums::InputBotInlineResult::Result(article.raw));
                }

                let switch_pm = match (switch_pm_text, switch_pm_param) {
                    (Some(text), Some(start_param)) => Some(tl::enums::InlineBotSwitchPm::Pm(
                        tl::types::InlineBotSwitchPm { text, start_param },
                    )),
                    _ => None,
                };

                client
                    .invoke(&tl::functions::messages::SetInlineBotResults {
                        gallery: false,
                        private: is_personal,
                        query_id,
                        results,
                        cache_time: cache_time as i32,
                        next_offset,
                        switch_pm,
                        switch_webview: None,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
        })
        .map_err(to_py_err)
    }

    /// One chat member as `chat_member` JSON (status, user, privileges).
    ///
    /// Raw `channels.getParticipant` (supergroups/channels) /
    /// `messages.getFullChat` (basic groups) — `getFullChat` is the same
    /// request grammers' `get_permissions` makes for groups, but the
    /// participants and the user objects the wire returns are kept instead
    /// of being reduced to a permissions summary.
    #[pyo3(signature = (chat_id, user_id))]
    fn get_chat_member(&self, py: Python<'_>, chat_id: i64, user_id: i64) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                if chat_ref.id.kind() == PeerKind::Channel {
                    let res = client
                        .invoke(&tl::functions::channels::GetParticipant {
                            channel: chat_ref.into(),
                            participant: user_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::channels::ChannelParticipant::Participant(p) = res;
                    let _ = ingest_peers(
                        &session,
                        &peers_full,
                        &wire_peers(&client, p.users.clone(), p.chats),
                    )
                    .await;
                    Ok(channel_member_json(&p.participant, &p.users))
                } else if chat_ref.id.kind() == PeerKind::Chat {
                    let full = client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: chat_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = full;
                    let _ = ingest_peers(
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
                        // No participant list: only the self member can be
                        // known, and this member is only it if it is us.
                        return Err(rpc_payload_name(400, "USER_NOT_PARTICIPANT", None));
                    };
                    let participant = participants
                        .participants
                        .into_iter()
                        .find(|p| p.user_id() == user_ref.id.bare_id().unwrap_or_default())
                        .ok_or_else(|| rpc_payload_name(400, "USER_NOT_PARTICIPANT", None))?;
                    Ok(chat_member_json(&participant, &full.users))
                } else {
                    Err(peer_id_invalid())
                }
            })
        });

        result.map_err(to_py_err).map(|v| v.to_string())
    }

    /// Number of members in a chat.
    ///
    /// Raw `channels.getParticipants` (the count comes with the response
    /// regardless of the page size) / `messages.getFullChat` for basic
    /// groups — the same figures grammers' `iter_participants().total()`
    /// reports, fetched with a one-item page instead of two hundred.
    fn get_chat_members_count(&self, py: Python<'_>, chat_id: i64) -> PyResult<usize> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: Result<usize, Value> = py.detach(move || {
            runtime().block_on(async move {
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
        });

        result.map_err(to_py_err)
    }

    /// One page of chat members as `{total, members}` JSON. `filter` is a
    /// pyrogram `ChatMembersFilter` value.
    #[pyo3(signature = (chat_id, filter = None, offset = 0, limit = 200))]
    fn get_chat_members(
        &self,
        py: Python<'_>,
        chat_id: i64,
        filter: Option<String>,
        offset: i32,
        limit: i32,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };

                if peer_ref.id.kind() != PeerKind::Channel {
                    // Basic groups have no server-side member filtering: report
                    // every participant and let the caller filter by status.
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
                    let members: Vec<Value> = participants
                        .participants
                        .iter()
                        .map(|p| chat_member_json(p, &full.users))
                        .collect();
                    return Ok((json!({"total": members.len(), "members": members}), refs));
                }

                let filter = filter.unwrap_or_else(|| "recent".to_string());
                let tl_filter = match filter.as_str() {
                    "administrators" => {
                        tl::enums::ChannelParticipantsFilter::ChannelParticipantsAdmins
                    }
                    "banned" | "restricted" => {
                        tl::enums::ChannelParticipantsFilter::ChannelParticipantsBanned(
                            tl::types::ChannelParticipantsBanned { q: String::new() },
                        )
                    }
                    "bots" => tl::enums::ChannelParticipantsFilter::ChannelParticipantsBots,
                    _ => tl::enums::ChannelParticipantsFilter::ChannelParticipantsRecent,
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
        });

        let (members, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(members.to_string())
    }

    /// Ban (and kick) a member. `until_date` is a unix timestamp, if any.
    ///
    /// Raw `channels.editBanned` / `messages.deleteChatUser` via
    /// `edit_banned_raw` — same wire calls as grammers' builder, with the
    /// reply's peers kept.
    #[pyo3(signature = (chat_id, user_id, until_date = None))]
    fn ban_chat_member(
        &self,
        py: Python<'_>,
        chat_id: i64,
        user_id: i64,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                let mut rights = all_allowed_banned_rights();
                rights.view_messages = true;
                rights.send_messages = true;
                rights.send_media = true;
                rights.send_stickers = true;
                rights.send_gifs = true;
                rights.send_games = true;
                rights.send_inline = true;
                rights.embed_links = true;
                rights.send_polls = true;
                rights.until_date = until_date.unwrap_or(0);

                edit_banned_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Unban a member (restore default permissions).
    ///
    /// The raw all-allowed `channels.editBanned` — "everything restored by
    /// default == unban" — with the reply's peers kept.
    #[pyo3(signature = (chat_id, user_id))]
    fn unban_chat_member(&self, py: Python<'_>, chat_id: i64, user_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                edit_banned_raw(
                    &client,
                    &session,
                    &peers_full,
                    chat_ref,
                    user_ref,
                    all_allowed_banned_rights(),
                )
                .await
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
    /// object (true == allowed).
    ///
    /// Raw `channels.editBanned` via `edit_banned_raw` — the flags grammers'
    /// builder sets, inverted the same way ("not allowed" == banned flag on).
    #[pyo3(signature = (chat_id, user_id, permissions_json, until_date = None))]
    fn restrict_chat_member(
        &self,
        py: Python<'_>,
        chat_id: i64,
        user_id: i64,
        permissions_json: String,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                let perms: Value = serde_json::from_str(&permissions_json)
                    .map_err(|e| err_payload("config", format!("invalid chat permissions: {e}")))?;
                let allowed = |key: &str| perms.get(key).and_then(Value::as_bool).unwrap_or(false);

                let mut rights = all_allowed_banned_rights();
                if !allowed("can_send_messages") {
                    rights.send_messages = true;
                }
                if !allowed("can_send_media_messages") {
                    rights.send_media = true;
                }
                if !allowed("can_send_other_messages") {
                    rights.send_stickers = true;
                    rights.send_gifs = true;
                    rights.send_games = true;
                    rights.send_inline = true;
                }
                if !allowed("can_send_polls") {
                    rights.send_polls = true;
                }
                if !allowed("can_add_web_page_previews") {
                    rights.embed_links = true;
                }
                if !allowed("can_change_info") {
                    rights.change_info = true;
                }
                if !allowed("can_invite_users") {
                    rights.invite_users = true;
                }
                if !allowed("can_pin_messages") {
                    rights.pin_messages = true;
                }
                rights.until_date = until_date.unwrap_or(0);

                edit_banned_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Promote or demote a member. `privileges_json` is a pyrogram
    /// `ChatPrivileges` object (all false == demote).
    ///
    /// Raw `channels.editAdmin` / `messages.editChatAdmin` via
    /// `edit_admin_raw` — same wire calls as grammers' builder, with the
    /// reply's peers kept.
    #[pyo3(signature = (chat_id, user_id, privileges_json))]
    fn promote_chat_member(
        &self,
        py: Python<'_>,
        chat_id: i64,
        user_id: i64,
        privileges_json: String,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, user_id).await?,
                };

                let privileges: Value = serde_json::from_str(&privileges_json)
                    .map_err(|e| err_payload("config", format!("invalid chat privileges: {e}")))?;
                let enabled = |key: &str| {
                    privileges
                        .get(key)
                        .and_then(Value::as_bool)
                        .unwrap_or(false)
                };

                let rights = tl::types::ChatAdminRights {
                    change_info: enabled("can_change_info"),
                    post_messages: enabled("can_post_messages"),
                    edit_messages: enabled("can_edit_messages"),
                    delete_messages: enabled("can_delete_messages"),
                    ban_users: enabled("can_restrict_members"),
                    invite_users: enabled("can_invite_users"),
                    pin_messages: enabled("can_pin_messages"),
                    add_admins: enabled("can_promote_members"),
                    anonymous: enabled("is_anonymous"),
                    manage_call: enabled("can_manage_video_chats"),
                    other: false,
                    manage_topics: false,
                    post_stories: false,
                    edit_stories: false,
                    delete_stories: false,
                    manage_direct_messages: false,
                    manage_ranks: false,
                };

                edit_admin_raw(&client, &session, &peers_full, chat_ref, user_ref, rights).await
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Pin a message in a chat.
    #[pyo3(signature = (chat_id, message_id, both_sides = false, silent = false))]
    fn pin_chat_message(
        &self,
        py: Python<'_>,
        chat_id: i64,
        message_id: i32,
        both_sides: bool,
        silent: bool,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                // Pins are visible to everyone by default; `both_sides` only
                // matters for channel comments and has no TL counterpart here.
                let _ = both_sides;
                let updates = client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: false,
                        pm_oneside: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(ingest_updates(&client, &session, &peers_full, &updates).await)
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Unpin one message.
    #[pyo3(signature = (chat_id, message_id))]
    fn unpin_chat_message(&self, py: Python<'_>, chat_id: i64, message_id: i32) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: CoreResult<PeerRefs> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                let updates = client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent: false,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: true,
                        pm_oneside: false,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                Ok(ingest_updates(&client, &session, &peers_full, &updates).await)
            })
        });

        self.cache_extend(result.map_err(to_py_err)?);
        Ok(())
    }

    /// Unpin every message in a chat.
    fn unpin_all_chat_messages(&self, py: Python<'_>, chat_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached = self.cached(chat_id);

        let result: CoreResult<()> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, &session, &peers_full, chat_id).await?,
                };
                // `messages.unpinAllMessages` returns a bare `Bool` — no
                // peer lists ride along.
                client
                    .invoke(&tl::functions::messages::UnpinAllMessages {
                        peer: peer_ref.into(),
                        saved_peer_id: None,
                        top_msg_id: None,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Resolve a @username (without the @) into a chat JSON, caching its ref.
    ///
    /// Raw `contacts.resolveUsername`: the `resolvedPeer` carries the peer
    /// *and* its users/chats lists — all of them are ingested, like
    /// grammers' method does, but with the wire response in hand.
    fn resolve_username(&self, py: Python<'_>, username: String) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);

        let result: CoreResult<Option<(Value, PeerRefs)>> = py.detach(move || {
            runtime().block_on(async move {
                let res = match client
                    .invoke(&tl::functions::contacts::ResolveUsername {
                        username: username.clone(),
                        referer: None,
                    })
                    .await
                {
                    Ok(res) => res,
                    // grammers maps this to "no such username".
                    Err(e) if e.is("USERNAME_NOT_OCCUPIED") => return Ok(None),
                    Err(e) => return Err(invocation_payload(&e)),
                };
                let tl::enums::contacts::ResolvedPeer::Peer(res) = res;

                let peers = wire_peers(&client, res.users, res.chats);
                let refs = ingest_peers(&session, &peers_full, &peers).await;
                let peer_id = PeerId::from(res.peer);
                let peer = peers
                    .iter()
                    .find(|peer| peer.id() == peer_id)
                    .cloned()
                    .ok_or_else(|| err_payload("other", "resolved peer missing from response"))?;
                Ok(Some((peer_json(&peer), refs)))
            })
        });

        match result.map_err(to_py_err)? {
            Some((chat, refs)) => {
                self.cache_extend(refs);
                Ok(Some(chat.to_string()))
            }
            None => Ok(None),
        }
    }

    /// Cancel any in-flight `next_update`, sync update state, close connections.
    /// `updates_only` leaves the sender pool alive so in-flight handler calls
    /// (e.g. replies) can still complete while the dispatcher drains.
    #[pyo3(signature = (updates_only = false))]
    fn stop(&self, py: Python<'_>, updates_only: bool) -> PyResult<()> {
        self.stopped.store(true, Ordering::SeqCst);
        if let Some(tx) = self.cancel_slot.lock().unwrap().take() {
            let _ = tx.send(());
        }

        let stream = self.stream.lock().unwrap().take();
        py.detach(move || {
            runtime().block_on(async move {
                if let Some(stream) = stream {
                    let _ = stream.sync_update_state().await;
                }
            })
        });

        // Ask the pool runner to finish; the session (sqlite) is already persisted.
        if !updates_only {
            self.handle.quit();
        }
        Ok(())
    }
}
