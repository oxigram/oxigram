//! Pyrogram → oxigram session conversion.
//!
//! `build_session` takes the data extracted from a Pyrogram `.session` sqlite
//! file (read by the Python side, which owns that schema) and writes it into a
//! fresh grammers `SqliteSession` — using only the public `Session` trait API,
//! so we never touch grammers' internal table layout.

use std::net::{Ipv4Addr, Ipv6Addr, SocketAddrV4, SocketAddrV6};
use std::str::FromStr;
use std::sync::Arc;

use grammers_session::storages::SqliteSession;
use grammers_session::types::{ChannelKind, DcOption, PeerAuth, PeerId, PeerInfo, PeerKind};
use grammers_session::Session;
use pyo3::prelude::*;
use serde_json::{json, Value};

use crate::client::bridge::{err_payload, to_py_err};
use crate::runtime::runtime;

/// Production DC addresses (public Telegram constants, the same list grammers
/// and Pyrogram hardcode; MTProto always speaks on port 443).
const DC_ADDRESSES: [(&str, &str); 5] = [
    ("149.154.175.53", "2001:b28:f23d:f001::a"),
    ("149.154.167.41", "2001:67c:4e8:f002::a"),
    ("149.154.175.100", "2001:b28:f23d:f003::a"),
    ("149.154.167.92", "2001:67c:4e8:f004::a"),
    ("91.108.56.104", "2001:b28:f23f:f005::a"),
];

fn dc_addresses(dc_id: i32) -> Option<(SocketAddrV4, SocketAddrV6)> {
    let index = dc_id.checked_sub(1)? as usize;
    let (v4, v6) = *DC_ADDRESSES.get(index)?;
    Some((
        SocketAddrV4::new(Ipv4Addr::from_str(v4).ok()?, 443),
        SocketAddrV6::new(Ipv6Addr::from_str(v6).ok()?, 443, 0, 0),
    ))
}

fn session_error(e: impl std::fmt::Display) -> Value {
    err_payload("session", format!("failed to write session: {e}"))
}

/// Build an oxigram (grammers `SqliteSession`) from Pyrogram session data.
///
/// Arguments:
/// * `target`     – path of the session file to create (must not exist)
/// * `home_dc_id` – Telegram datacenter the auth key belongs to
/// * `auth_key`   – 256-byte permanent MTProto auth key
/// * `self_json`  – `{"id", "is_bot", "access_hash"}` for the logged-in account
/// * `peers_json` – JSON array of `{"id", "access_hash", "type"}` peers,
///                   with `id` in Pyrogram's marked (Bot API) form and `type`
///                   one of user/bot/group/supergroup/channel
///
/// Returns a JSON summary.
#[pyfunction]
// The `auth_key: "bytes"` annotation only feeds stub generation (maturin
// generate-stubs): at runtime pyo3's `Vec<u8>` already extracts from bytes.
#[pyo3(signature = (target, home_dc_id, auth_key: "bytes", self_json, peers_json))]
pub fn build_session(
    py: Python<'_>,
    target: String,
    home_dc_id: i32,
    auth_key: Vec<u8>,
    self_json: Option<String>,
    peers_json: String,
) -> PyResult<String> {
    if auth_key.len() != 256 {
        return Err(to_py_err(err_payload(
            "config",
            format!("auth key must be 256 bytes, got {}", auth_key.len()),
        )));
    }

    let (ipv4, ipv6) = match dc_addresses(home_dc_id) {
        Some(addrs) => addrs,
        None => {
            return Err(to_py_err(err_payload(
                "config",
                format!("unknown datacenter id {home_dc_id} (expected 1..=5)"),
            )))
        }
    };

    if std::path::Path::new(&target).exists() {
        return Err(to_py_err(err_payload(
            "config",
            format!("target session already exists: {target}"),
        )));
    }

    let key: [u8; 256] = auth_key.try_into().expect("length checked above");

    let summary: Result<Value, Value> = py.detach(move || {
        runtime().block_on(async move {
            let session =
                Arc::new(SqliteSession::open(&target).await.map_err(|e| {
                    err_payload("io", format!("cannot create target session: {e}"))
                })?);

            // Home DC + its permanent auth key (grammers keeps keys inside DcOption).
            session
                .set_home_dc_id(home_dc_id)
                .await
                .map_err(session_error)?;
            session
                .set_dc_option(&DcOption {
                    id: home_dc_id,
                    ipv4,
                    ipv6,
                    auth_key: Some(key),
                })
                .await
                .map_err(session_error)?;

            let mut self_user_set = false;

            // The logged-in account, marked as the self user.
            if let Some(payload) = self_json.as_deref() {
                let data: Value = serde_json::from_str(payload)
                    .map_err(|e| err_payload("config", format!("bad self payload: {e}")))?;
                let id = data
                    .get("id")
                    .and_then(Value::as_i64)
                    .ok_or_else(|| err_payload("config", "self payload missing id"))?;

                session
                    .cache_peer(&PeerInfo::User {
                        id,
                        auth: data
                            .get("access_hash")
                            .and_then(Value::as_i64)
                            .map(PeerAuth::from_hash),
                        bot: data.get("is_bot").and_then(Value::as_bool),
                        is_self: Some(true),
                    })
                    .await
                    .map_err(session_error)?;
                self_user_set = true;
            }

            // Peer cache: access hashes so chats stay resolvable by id.
            let peers: Vec<Value> = serde_json::from_str(&peers_json)
                .map_err(|e| err_payload("config", format!("bad peers payload: {e}")))?;

            let mut converted = 0usize;
            let mut skipped = 0usize;

            for peer in peers {
                let marked = peer.get("id").and_then(Value::as_i64);
                let hash = peer.get("access_hash").and_then(Value::as_i64);
                let kind = peer.get("type").and_then(Value::as_str).unwrap_or("");

                let peer_id = match marked.and_then(PeerId::from_bot_api_dialog_id) {
                    Some(peer_id) => peer_id,
                    None => {
                        skipped += 1;
                        continue;
                    }
                };

                // The type must agree with the kind the marked id encodes,
                // or the peer would be cached under the wrong kind.
                let expected = match kind {
                    "user" | "bot" => PeerKind::User,
                    "group" => PeerKind::Chat,
                    "supergroup" | "channel" => PeerKind::Channel,
                    _ => {
                        skipped += 1;
                        continue;
                    }
                };
                if peer_id.kind() != expected {
                    skipped += 1;
                    continue;
                }
                let id = peer_id.bare_id_unchecked();

                let info = match kind {
                    "user" | "bot" => PeerInfo::User {
                        id,
                        auth: hash.map(PeerAuth::from_hash),
                        bot: Some(kind == "bot"),
                        is_self: None,
                    },
                    "group" => PeerInfo::Chat { id },
                    "supergroup" => PeerInfo::Channel {
                        id,
                        auth: hash.map(PeerAuth::from_hash),
                        kind: Some(ChannelKind::Megagroup),
                    },
                    _ => PeerInfo::Channel {
                        id,
                        auth: hash.map(PeerAuth::from_hash),
                        kind: Some(ChannelKind::Broadcast),
                    },
                };

                session.cache_peer(&info).await.map_err(session_error)?;
                converted += 1;
            }

            Ok(json!({
                "target": target,
                "home_dc": home_dc_id,
                "auth_key_stored": true,
                "self_user_set": self_user_set,
                "peers_converted": converted,
                "peers_skipped": skipped,
            }))
        })
    });

    summary.map_err(to_py_err).map(|v| v.to_string())
}
