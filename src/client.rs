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
use grammers_client::message::{InputMessage, Message};
use grammers_client::peer::Peer;
use grammers_client::sender::{SenderPool, SenderPoolFatHandle};
use grammers_client::update::Update;
use grammers_client::InvocationError;
use grammers_session::storages::SqliteSession;
use grammers_session::types::{PeerId, PeerRef};
use grammers_session::updates::UpdatesLike;
use pyo3::prelude::*;
use serde_json::{json, Value};
use tokio::sync::{mpsc, oneshot};

use crate::convert::{message_json, peer_json, update_json, user_json};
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

/// Resolve a peer we have never seen from its marked (Bot API) id.
async fn resolve_ref(client: &Client, chat_id: i64) -> Result<PeerRef, Value> {
    let peer_id = PeerId::from_bot_api_dialog_id(chat_id)
        .ok_or_else(|| err_payload("config", format!("invalid chat id: {chat_id}")))?;

    let peer = client
        .resolve_peer(peer_id.to_ambient_ref())
        .await
        .map_err(|e| invocation_payload(&e))?;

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

// ---------------------------------------------------------------------------
// PyClient

#[pyclass]
pub struct PyClient {
    api_hash: String,
    client: Client,
    handle: SenderPoolFatHandle,
    /// marked chat id -> peer ref (access hash), filled from updates and sends.
    peers: Mutex<HashMap<i64, PeerRef>>,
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

        let result: CoreResult<(Option<Value>, PeerRefs)> = py.detach(|| {
            runtime().block_on(async {
                tokio::select! {
                    _ = rx => Ok((None, Vec::new())),
                    outcome = async {
                        match stream.next().await {
                            Ok(update) => {
                                let refs = match &update {
                                    Update::NewMessage(message) | Update::MessageEdited(message) => {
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
        let result: CoreResult<(Value, PeerRefs)> = py.detach(|| {
            runtime().block_on(async {
                let user = client.get_me().await.map_err(|e| invocation_payload(&e))?;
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

    /// Send a text message; `parse_mode` is "markdown" | "html" | "none".
    #[pyo3(signature = (chat_id, text, parse_mode = "markdown", reply_to_message_id = None, link_preview = true))]
    fn send_message(
        &self,
        py: Python<'_>,
        chat_id: i64,
        text: String,
        parse_mode: &str,
        reply_to_message_id: Option<i32>,
        link_preview: bool,
    ) -> PyResult<String> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: CoreResult<(Value, PeerRefs)> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };

                let input = match parse_mode {
                    "html" => InputMessage::new().html(text.as_str()),
                    "none" => InputMessage::new().text(text.as_str()),
                    _ => InputMessage::new().markdown(text.as_str()),
                }
                .reply_to(reply_to_message_id)
                .link_preview(link_preview);

                let message = client
                    .send_message(peer_ref, input)
                    .await
                    .map_err(|e| invocation_payload(&e))?;

                let refs = collect_refs(&message).await;
                Ok((message_json(&message), refs))
            })
        });

        let (message, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(message.to_string())
    }

    /// Edit the text of an existing message.
    #[pyo3(signature = (chat_id, message_id, text, parse_mode = "markdown"))]
    fn edit_message_text(
        &self,
        py: Python<'_>,
        chat_id: i64,
        message_id: i32,
        text: String,
        parse_mode: &str,
    ) -> PyResult<()> {
        let client = self.client.clone();
        let cached = self.cached(chat_id);

        let result: Result<(), Value> = py.detach(move || {
            runtime().block_on(async move {
                let peer_ref = match cached {
                    Some(peer_ref) => peer_ref,
                    None => resolve_ref(&client, chat_id).await?,
                };

                let input = match parse_mode {
                    "html" => InputMessage::new().html(text.as_str()),
                    "none" => InputMessage::new().text(text.as_str()),
                    _ => InputMessage::new().markdown(text.as_str()),
                };

                client
                    .edit_message(peer_ref, message_id, input)
                    .await
                    .map_err(|e| invocation_payload(&e))
            })
        });

        result.map_err(to_py_err)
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

    /// Resolve a @username (without the @) into a chat JSON, caching its ref.
    fn resolve_username(&self, py: Python<'_>, username: String) -> PyResult<Option<String>> {
        let client = self.client.clone();

        let result: CoreResult<Option<(Value, PeerRefs)>> = py.detach(move || {
            runtime().block_on(async move {
                match client.resolve_username(&username).await {
                    Ok(Some(peer)) => {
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
    fn stop(&self, py: Python<'_>) -> PyResult<()> {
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
        self.handle.quit();
        Ok(())
    }
}
