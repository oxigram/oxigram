//! `PyClient` — the PyO3 surface of the oxigram core (DESIGN.md §2.3).
//!
//! Threading contract:
//! * every method is blocking and may be called from any thread;
//! * the GIL is detached (`py.detach`) for the entire duration of the call;
//! * results cross the boundary as JSON text or primitives only;
//! * errors surface as `OxigramError` carrying a JSON payload which the Python
//!   layer maps onto the Pyrogram error hierarchy (`oxigram/errors.py`).

use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use grammers_client::client::{Client, UpdateStream, UpdatesConfiguration};
use grammers_client::message::{Button, InputMessage, Message, ReplyMarkup};
use grammers_client::parsers::{parse_html_message, parse_markdown_message};
use grammers_client::peer::Peer;
use grammers_client::sender::{SenderPool, SenderPoolFatHandle};
use grammers_client::update::{Article, Update};
use grammers_client::InvocationError;
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerId, PeerKind, PeerRef};
use grammers_session::updates::UpdatesLike;
use grammers_tl_types as tl;
use pyo3::prelude::*;
use serde_json::{json, Value};
use tokio::sync::{mpsc, oneshot};

use crate::convert::{
    channel_member_json, chat_json_stub, chat_member_json, edited_message_json, message_json,
    peer_json, update_json, user_json, MEMBER_STATUS_ADMIN, MEMBER_STATUS_BANNED,
    MEMBER_STATUS_CREATOR, MEMBER_STATUS_LEFT, MEMBER_STATUS_MEMBER,
};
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

/// Resolve an unknown marked (Bot API) chat id into a full `Peer`.
async fn resolve_peer_obj(client: &Client, chat_id: i64) -> Result<Peer, Value> {
    let peer_id = PeerId::from_bot_api_dialog_id(chat_id)
        .ok_or_else(|| err_payload("config", format!("invalid chat id: {chat_id}")))?;

    // `resolve_peer` returns `Dropped` when the peer cannot be fetched (no
    // access hash without having seen it first, deleted account, …) — which
    // Telegram surfaces as a 400 PEER_ID_INVALID.
    client
        .resolve_peer(peer_id.to_ambient_ref())
        .await
        .map_err(|e| match e {
            InvocationError::Dropped => peer_id_invalid(),
            e => invocation_payload(&e),
        })
}

/// Build a grammers `ReplyMarkup` (inline keyboard) from the JSON form the
/// Python layer sends: rows of buttons with `text` + `callback_data` or `url`.
fn reply_markup_from_json(markup: Option<&str>) -> Option<ReplyMarkup> {
    let markup = markup?;
    let value: Value = serde_json::from_str(markup).ok()?;
    let rows = value.as_array()?;

    let mut buttons: Vec<Vec<Button>> = Vec::with_capacity(rows.len());
    for row in rows {
        let row = row.as_array()?;
        let mut row_buttons = Vec::with_capacity(row.len());
        for button in row {
            let text = button.get("text").and_then(Value::as_str)?;
            let data = button.get("callback_data").and_then(Value::as_str);
            let url = button.get("url").and_then(Value::as_str);
            match (data, url) {
                (Some(data), _) => row_buttons.push(Button::data(text, data.as_bytes().to_vec())),
                (_, Some(url)) => row_buttons.push(Button::url(text, url)),
                (None, None) => return None,
            }
        }
        buttons.push(row_buttons);
    }

    Some(ReplyMarkup::from_buttons(&buttons))
}

/// Build the raw inline keyboard for direct `invoke` calls from the same JSON
/// form `reply_markup_from_json` handles — the same wire format grammers'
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

/// Collect the ref of an arbitrary peer.
async fn peer_ref_of(peer: &Peer) -> Option<PeerRef> {
    peer.to_ref().await.ok().flatten()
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
async fn resolve_ref(client: &Client, chat_id: i64) -> Result<PeerRef, Value> {
    peer_to_ref(&resolve_peer_obj(client, chat_id).await?, chat_id).await
}

// ---------------------------------------------------------------------------
// PyClient

#[pyclass]
pub struct PyClient {
    api_hash: String,
    client: Client,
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

        let (client, _session, handle, updates_rx) = runtime().block_on(async {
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
    fn sign_in_bot(&self, py: Python<'_>, token: String) -> PyResult<Option<String>> {
        let client = self.client.clone();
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
                    cache_full_peer(&peers_full, &Peer::User(user.clone()));

                    let mut refs: PeerRefs = Vec::new();
                    if let Some(peer_ref) = user.to_ref().await.ok().flatten() {
                        if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                            refs.push((id, peer_ref));
                        }
                    }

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
    fn get_me(&self, py: Python<'_>) -> PyResult<String> {
        let client = self.client.clone();
        let peers_full = Arc::clone(&self.peers_full);
        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async {
                let user = client.get_me().await.map_err(|e| invocation_payload(&e))?;
                // The self peer makes sends to "me" (Saved Messages)
                // self-contained too.
                cache_full_peer(&peers_full, &Peer::User(user.clone()));
                let mut refs: PeerRefs = Vec::new();
                if let Some(peer_ref) = user.to_ref().await.ok().flatten() {
                    if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                        refs.push((id, peer_ref));
                    }
                }
                Ok((user_json(&user), refs))
            })
        });

        let (me, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(me.to_string())
    }

    /// Send a text message; `parse_mode` is "markdown" | "html" | "none";
    /// `reply_markup_json` is the serialized inline keyboard, if any.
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
        let cached = self.cached(chat_id);
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref());
        let peers_full = Arc::clone(&self.peers_full);

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => {
                        // Never-seen peer: resolving the full object once
                        // yields the ref to send with *and* the chat metadata
                        // the short-sent patch below may need — no second
                        // fetch.
                        let peer = resolve_peer_obj(&client, chat_id).await?;
                        cache_full_peer(&peers_full, &peer);
                        peer_to_ref(&peer, chat_id).await?
                    }
                };

                let input = match parse_mode {
                    "html" => InputMessage::new().html(text.as_str()),
                    "none" => InputMessage::new().text(text.as_str()),
                    _ => InputMessage::new().markdown(text.as_str()),
                }
                .reply_to(reply_to_message_id)
                .link_preview(link_preview);

                let input = match reply_markup {
                    Some(markup) => input.reply_markup(markup),
                    None => input,
                };

                let message = client
                    .send_message(peer_ref, input)
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                // Private-chat sends come back as `updateShortSentMessage`,
                // which carries no peer list — grammers hands the message an
                // empty peer map, so `chat` would be null. Bots edit and
                // reply through the returned message's chat, so fill it from
                // the full-peer cache (the user a private reply goes to has
                // typically just been seen in the very update that triggered
                // it; resolutions feed the cache too). Only a never-seen peer
                // pays one resolve; group sends echo the full `Updates` with
                // users/chats and are unaffected.
                let mut message_value = message_json(&message);
                if message_value["chat"].is_null() {
                    // Read and drop the lock before any await: the resolve
                    // below may take arbitrarily long.
                    let cached_full = peers_full.lock().unwrap().get(&chat_id).cloned();
                    let chat = match cached_full {
                        Some(peer) => peer_json(&peer),
                        None => match resolve_peer_obj(&client, chat_id).await {
                            Ok(peer) => {
                                cache_full_peer(&peers_full, &peer);
                                peer_json(&peer)
                            }
                            Err(_) => chat_json_stub(chat_id, "private"),
                        },
                    };
                    message_value["chat"] = chat;
                }

                let refs = collect_refs(&message).await;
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
        let cached = self.cached(chat_id);
        let reply_markup = raw_reply_markup_from_json(reply_markup_json.as_deref());

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };

                // Same parsing `InputMessage::markdown`/`html` would apply;
                // plain text needs no entities (grammers passes `None` too).
                let (text, entities) = match parse_mode {
                    "html" => parse_html_message(&text),
                    "none" => (text, Vec::new()),
                    _ => parse_markdown_message(&text),
                };

                let updates = client
                    .invoke(&tl::functions::messages::EditMessage {
                        no_webpage: !link_preview,
                        invert_media: false,
                        peer: peer_ref.into(),
                        id: message_id,
                        message: Some(text.clone()),
                        media: None,
                        reply_markup,
                        entities: (!entities.is_empty()).then_some(entities),
                        schedule_date: None,
                        schedule_repeat_period: None,
                        quick_reply_shortcut_id: None,
                        rich_message: None,
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                Ok(edited_message_json(&updates, chat_id, message_id, &text))
            })
        });

        result.map(|v| v.to_string()).map_err(to_py_err)
    }

    /// Delete messages; returns the number actually deleted.
    #[pyo3(signature = (chat_id, message_ids))]
    fn delete_messages(
        &self,
        py: Python<'_>,
        chat_id: i64,
        message_ids: Vec<i32>,
    ) -> PyResult<usize> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: Result<usize, Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };

                client
                    .delete_messages(peer_ref, &message_ids)
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Fetch one or more users by marked id; returns a JSON array of `user`.
    fn get_users(&self, py: Python<'_>, user_ids: Vec<i64>) -> PyResult<String> {
        let client = self.client.clone();
        let peers_full = Arc::clone(&self.peers_full);
        let cached: Vec<Option<PeerRef>> = user_ids.iter().map(|id| self.cached(*id)).collect();

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let mut users = Vec::with_capacity(user_ids.len());
                for (id, cached) in user_ids.iter().zip(cached) {
                    let peer = match cached {
                        Some(peer_ref) => client
                            .resolve_peer(peer_ref)
                            .await
                            .map_err(|e| invocation_payload(&e))?,
                        None => resolve_peer_obj(&client, *id).await?,
                    };
                    cache_full_peer(&peers_full, &peer);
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
    #[pyo3(signature = (chat_id, user_id))]
    fn get_chat_member(&self, py: Python<'_>, chat_id: i64, user_id: i64) -> PyResult<String> {
        let client = self.client.clone();
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, user_id).await?,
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
                    Ok(channel_member_json(&p.participant, &p.users))
                } else if chat_ref.id.kind() == PeerKind::Chat {
                    let permissions = client
                        .get_permissions(chat_ref, user_ref)
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let status = if permissions.is_creator() {
                        MEMBER_STATUS_CREATOR
                    } else if permissions.is_admin() {
                        MEMBER_STATUS_ADMIN
                    } else if permissions.is_banned() {
                        MEMBER_STATUS_BANNED
                    } else if permissions.has_left() {
                        MEMBER_STATUS_LEFT
                    } else {
                        MEMBER_STATUS_MEMBER
                    };
                    let user = match client
                        .resolve_peer(user_ref)
                        .await
                        .map_err(|e| invocation_payload(&e))?
                    {
                        Peer::User(user) => user_json(&user),
                        _ => Value::Null,
                    };
                    Ok(json!({
                        "status": status,
                        "user": user,
                        "privileges": Value::Null,
                        "banned_rights": Value::Null,
                    }))
                } else {
                    Err(peer_id_invalid())
                }
            })
        });

        result.map_err(to_py_err).map(|v| v.to_string())
    }

    /// Number of members in a chat.
    fn get_chat_members_count(&self, py: Python<'_>, chat_id: i64) -> PyResult<usize> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: Result<usize, Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let mut iter = client.iter_participants(peer_ref);
                iter.total().await.map_err(|e| invocation_payload(&e))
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
        let cached = self.cached(chat_id);

        let result: CoreResult<Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };

                if peer_ref.id.kind() != PeerKind::Channel {
                    // Basic groups have no server-side member filtering: report
                    // every participant and let the caller filter by status.
                    // (No user objects are carried by this response; `user`
                    // stays null unless the caller already knows the peer.)
                    let res = client
                        .invoke(&tl::functions::messages::GetFullChat {
                            chat_id: peer_ref.into(),
                        })
                        .await
                        .map_err(|e| invocation_payload(&e))?;
                    let tl::enums::messages::ChatFull::Full(full) = res;
                    let tl::enums::ChatFull::Full(chat_full) = full.full_chat else {
                        return Err(err_payload("other", "unexpected ChatFull response"));
                    };
                    let tl::enums::ChatParticipants::Participants(participants) =
                        chat_full.participants
                    else {
                        return Err(err_payload("other", "unexpected participants response"));
                    };
                    let members: Vec<Value> = participants
                        .participants
                        .iter()
                        .map(|p| chat_member_json(p, &[]))
                        .collect();
                    return Ok(json!({"total": members.len(), "members": members}));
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

                let (count, participants, users) = match res {
                    tl::enums::channels::ChannelParticipants::Participants(p) => {
                        (p.count, p.participants, p.users)
                    }
                    tl::enums::channels::ChannelParticipants::NotModified => {
                        return Err(err_payload("other", "participants not modified"))
                    }
                };

                let members: Vec<Value> = participants
                    .iter()
                    .map(|p| channel_member_json(p, &users))
                    .collect();
                Ok(json!({"total": count, "members": members}))
            })
        });

        result.map_err(to_py_err).map(|v| v.to_string())
    }

    /// Ban (and kick) a member. `until_date` is a unix timestamp, if any.
    #[pyo3(signature = (chat_id, user_id, until_date = None))]
    fn ban_chat_member(
        &self,
        py: Python<'_>,
        chat_id: i64,
        user_id: i64,
        until_date: Option<i32>,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, user_id).await?,
                };

                let mut builder = client
                    .set_banned_rights(chat_ref, user_ref)
                    .view_messages(false)
                    .send_messages(false)
                    .send_media(false)
                    .send_stickers(false)
                    .send_gifs(false)
                    .send_games(false)
                    .send_inline(false)
                    .embed_link_previews(false)
                    .send_polls(false);
                if let Some(until) = until_date {
                    builder = builder.until(until);
                }
                builder.await.map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Unban a member (restore default permissions).
    #[pyo3(signature = (chat_id, user_id))]
    fn unban_chat_member(&self, py: Python<'_>, chat_id: i64, user_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, user_id).await?,
                };

                // All rights restored by default == unban.
                client
                    .set_banned_rights(chat_ref, user_ref)
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
    /// object (true == allowed).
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
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, user_id).await?,
                };

                let perms: Value = serde_json::from_str(&permissions_json)
                    .map_err(|e| err_payload("config", format!("invalid chat permissions: {e}")))?;
                let allowed = |key: &str| perms.get(key).and_then(Value::as_bool).unwrap_or(false);

                let mut builder = client.set_banned_rights(chat_ref, user_ref);
                if !allowed("can_send_messages") {
                    builder = builder.send_messages(false);
                }
                if !allowed("can_send_media_messages") {
                    builder = builder.send_media(false);
                }
                if !allowed("can_send_other_messages") {
                    builder = builder
                        .send_stickers(false)
                        .send_gifs(false)
                        .send_games(false)
                        .send_inline(false);
                }
                if !allowed("can_send_polls") {
                    builder = builder.send_polls(false);
                }
                if !allowed("can_add_web_page_previews") {
                    builder = builder.embed_link_previews(false);
                }
                if !allowed("can_change_info") {
                    builder = builder.change_info(false);
                }
                if !allowed("can_invite_users") {
                    builder = builder.invite_users(false);
                }
                if !allowed("can_pin_messages") {
                    builder = builder.pin_messages(false);
                }
                if let Some(until) = until_date {
                    builder = builder.until(until);
                }
                builder.await.map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Promote or demote a member. `privileges_json` is a pyrogram
    /// `ChatPrivileges` object (all false == demote).
    #[pyo3(signature = (chat_id, user_id, privileges_json))]
    fn promote_chat_member(
        &self,
        py: Python<'_>,
        chat_id: i64,
        user_id: i64,
        privileges_json: String,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let chat_cached = self.cached(chat_id);
        let user_cached = self.cached(user_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let chat_ref = match chat_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                let user_ref = match user_cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, user_id).await?,
                };

                let privileges: Value = serde_json::from_str(&privileges_json)
                    .map_err(|e| err_payload("config", format!("invalid chat privileges: {e}")))?;
                let enabled = |key: &str| {
                    privileges
                        .get(key)
                        .and_then(Value::as_bool)
                        .unwrap_or(false)
                };

                client
                    .set_admin_rights(chat_ref, user_ref)
                    .change_info(enabled("can_change_info"))
                    .post_messages(enabled("can_post_messages"))
                    .edit_messages(enabled("can_edit_messages"))
                    .delete_messages(enabled("can_delete_messages"))
                    .ban_users(enabled("can_restrict_members"))
                    .invite_users(enabled("can_invite_users"))
                    .pin_messages(enabled("can_pin_messages"))
                    .add_admins(enabled("can_promote_members"))
                    .manage_call(enabled("can_manage_video_chats"))
                    .anonymous(enabled("is_anonymous"))
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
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
        let cached = self.cached(chat_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                // Pins are visible to everyone by default; `both_sides` only
                // matters for channel comments and has no TL counterpart here.
                let _ = both_sides;
                client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: false,
                        pm_oneside: false,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Unpin one message.
    #[pyo3(signature = (chat_id, message_id))]
    fn unpin_chat_message(&self, py: Python<'_>, chat_id: i64, message_id: i32) -> PyResult<()> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
                client
                    .invoke(&tl::functions::messages::UpdatePinnedMessage {
                        silent: false,
                        peer: peer_ref.into(),
                        id: message_id,
                        unpin: true,
                        pm_oneside: false,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
    }

    /// Unpin every message in a chat.
    fn unpin_all_chat_messages(&self, py: Python<'_>, chat_id: i64) -> PyResult<()> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };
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
    fn resolve_username(&self, py: Python<'_>, username: String) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let peers_full = Arc::clone(&self.peers_full);

        let result: CoreResult<Option<(Value, PeerRefs)>> = py.detach(move || {
            runtime().block_on(async move {
                match client.resolve_username(&username).await {
                    Ok(Some(peer)) => {
                        cache_full_peer(&peers_full, &peer);
                        let mut refs: PeerRefs = Vec::new();
                        if let Some(peer_ref) = peer_ref_of(&peer).await {
                            if let Some(id) = peer_ref.id.bot_api_dialog_id() {
                                refs.push((id, peer_ref));
                            }
                        }
                        Ok(Some((peer_json(&peer), refs)))
                    }
                    Ok(None) => Ok(None),
                    Err(e) => Err(invocation_payload(&e)),
                }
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
