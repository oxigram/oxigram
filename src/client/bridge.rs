//! What crosses the Rust→Python boundary: error payloads, and the `Schema`
//! values native methods return.
//!
//! Every native fault — RPC errors from Telegram, transport faults, bridge
//! and config mistakes — becomes one JSON payload
//! `{"kind", "message", "code", "name", "value"}`; `to_py_err` wraps it in
//! the `OxigramError` the Python layer maps onto the Pyrogram error
//! hierarchy (`oxigram/errors.py`).

use grammers_client::InvocationError;
use pyo3::inspect::PyStaticExpr;
use pyo3::prelude::*;
use serde_json::{json, Value};

use crate::convert::value_to_pyobject;
use crate::OxigramError;

/// Native work result with the JSON error payload channel (`to_py_err` maps it).
pub(crate) type CoreResult<T> = Result<T, Value>;

/// Map a spawned-task panic (or runtime shutdown) onto the core error channel.
pub(crate) fn native_task_panic(error: tokio::task::JoinError) -> PyErr {
    to_py_err(err_payload(
        "other",
        format!("the native task failed: {error}"),
    ))
}

// ---------------------------------------------------------------------------
// Error payloads

pub(crate) fn err_payload(kind: &str, message: impl Into<String>) -> Value {
    json!({"kind": kind, "message": message.into()})
}

pub(crate) fn rpc_payload(rpc: &grammers_client::sender::RpcError) -> Value {
    json!({
        "kind": "rpc",
        "message": format!("Telegram says: [{} {}]", rpc.code, rpc.name),
        "code": rpc.code,
        "name": rpc.name.to_string(),
        "value": rpc.value,
        "rpc": rpc.caused_by.map(request_name),
    })
}

/// The request a constructor id names, spelled like Pyrogram's raw class
/// path: `messages.sendMessage` becomes `messages.SendMessage`.
fn request_name(constructor_id: u32) -> String {
    let name = grammers_tl_types::name_for_id(constructor_id);
    let (namespace, function) = name.rsplit_once('.').unwrap_or(("", name));
    let mut chars = function.chars();
    let function: String = chars
        .next()
        .map(|first| first.to_uppercase().chain(chars).collect())
        .unwrap_or_default();
    if namespace.is_empty() {
        function
    } else {
        format!("{namespace}.{function}")
    }
}

pub(crate) fn invocation_payload(error: &InvocationError) -> Value {
    match error {
        InvocationError::Rpc(rpc) => rpc_payload(rpc),
        InvocationError::Dropped(reason) => err_payload("dropped", *reason),
        InvocationError::Io(e) => err_payload("io", e.to_string()),
        InvocationError::Transport(e) => err_payload("transport", e.to_string()),
        InvocationError::Deserialize(e) => err_payload("deserialize", e.to_string()),
        InvocationError::Session(e) => err_payload("session", e.to_string()),
        InvocationError::InvalidDc => err_payload("invalid_dc", "unknown datacenter"),
        _ => err_payload("other", error.to_string()),
    }
}

// ---------------------------------------------------------------------------
// Results

/// A schema `Value` a native method returns: it reaches Python as the dict
/// (or list, or primitive) it describes, built directly rather than sent as
/// JSON text for the Python side to parse again.
pub(crate) struct Schema(pub(crate) Value);

impl From<Value> for Schema {
    fn from(value: Value) -> Self {
        Self(value)
    }
}

impl<'py> IntoPyObject<'py> for Schema {
    type Target = PyAny;
    type Output = Bound<'py, PyAny>;
    type Error = PyErr;

    const OUTPUT_TYPE: PyStaticExpr = <Py<PyAny> as IntoPyObject<'py>>::OUTPUT_TYPE;

    fn into_pyobject(self, py: Python<'py>) -> PyResult<Self::Output> {
        Ok(value_to_pyobject(py, &self.0)?.into_bound(py))
    }
}

pub(crate) fn to_py_err(payload: Value) -> PyErr {
    PyErr::new::<OxigramError, String>(payload.to_string())
}

pub(crate) fn config_err(message: impl Into<String>) -> PyErr {
    to_py_err(err_payload("config", message))
}

/// Telegram's PEER_ID_INVALID, raised when an id cannot be resolved to a peer
/// (never seen, deleted account, wrong prefix…).
pub(crate) fn peer_id_invalid() -> Value {
    rpc_payload_name(400, "PEER_ID_INVALID", None)
}

/// An RPC error payload built from parts (rather than a grammers `RpcError`).
pub(crate) fn rpc_payload_name(code: i32, name: &str, value: Option<Value>) -> Value {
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

#[cfg(test)]
mod tests {
    use super::*;
    use grammers_tl_types::Identifiable;

    #[test]
    fn request_name_spells_the_pyrogram_class_path() {
        assert_eq!(
            request_name(grammers_tl_types::functions::messages::SendMessage::CONSTRUCTOR_ID),
            "messages.SendMessage"
        );
        assert_eq!(
            request_name(grammers_tl_types::functions::Ping::CONSTRUCTOR_ID),
            "Ping"
        );
    }
}
