//! What crosses the Rust↔Python boundary: error payloads, the `Schema`
//! values native methods return, and the typed `Arg`s they take.
//!
//! Every native fault — RPC errors from Telegram, transport faults, bridge
//! and config mistakes — becomes one JSON payload
//! `{"kind", "message", "code", "name", "value"}`; `to_py_err` wraps it in
//! the `OxigramError` the Python layer maps onto the Pyrogram error
//! hierarchy (`oxigram/errors.py`).

use grammers_client::InvocationError;
use pyo3::inspect::PyStaticExpr;
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyInt, PyList, PyString, PyTuple};
use serde::Deserialize;
use serde::de::DeserializeOwned;
use serde_json::{Value, json};

use crate::OxigramError;
use crate::convert::value_to_pyobject;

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
    let (name, value) = rpc_name_and_value(&rpc.name, rpc.value);
    json!({
        "kind": "rpc",
        "message": format!("Telegram says: [{} {}]", rpc.code, name),
        "code": rpc.code,
        "name": name,
        "value": value,
        "rpc": rpc.caused_by.map(request_name),
    })
}

/// An RPC error's id without its number, and the number, as Pyrogram reads
/// them: the value is the first `_<digits>` word (`FLOOD_WAIT_31` is
/// `FLOOD_WAIT` and 31). grammers already split the id that way when its
/// first digit run was such a word; when it was not (`2FA_CONFIRM_WAIT_604800`,
/// `MD5_CHECKSUM_INVALID`), grammers took that run as the value and left the
/// id whole, so the split is redone here.
fn rpc_name_and_value(name: &str, value: Option<u32>) -> (String, Option<u32>) {
    if !name.bytes().any(|b| b.is_ascii_digit()) {
        return (name.to_string(), value);
    }
    let mut kept: Vec<&str> = Vec::new();
    let mut value = None;
    for (i, word) in name.split('_').enumerate() {
        let numeric = !word.is_empty() && word.bytes().all(|b| b.is_ascii_digit());
        if i > 0 && numeric {
            value = value.or_else(|| word.parse().ok());
        } else {
            kept.push(word);
        }
    }
    (kept.join("_"), value)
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

// ---------------------------------------------------------------------------
// Arguments

/// A structured argument: the dicts, lists and primitives the Python layer
/// passes, deserialized into the typed `T` that describes them. A value of
/// the wrong shape raises a config error naming what was wrong with it.
pub(crate) struct Arg<T>(pub(crate) T);

impl<'a, 'py, T: DeserializeOwned> FromPyObject<'a, 'py> for Arg<T> {
    type Error = PyErr;

    const INPUT_TYPE: PyStaticExpr = <Py<PyAny> as FromPyObject<'a, 'py>>::INPUT_TYPE;

    fn extract(obj: Borrowed<'a, 'py, PyAny>) -> PyResult<Self> {
        let value = pyobject_to_value(&obj)?;
        serde_json::from_value(value)
            .map(Arg)
            .map_err(|e| config_err(format!("invalid {}: {e}", short_type_name::<T>())))
    }
}

/// A boolean argument field where `null` means false, as a missing one
/// does (with `#[serde(default)]`).
pub(crate) fn flag<'de, D: serde::Deserializer<'de>>(deserializer: D) -> Result<bool, D::Error> {
    Ok(Option::<bool>::deserialize(deserializer)?.unwrap_or(false))
}

/// An argument field where `null` means the type's default, as a missing
/// one does (with `#[serde(default)]`).
pub(crate) fn or_default<'de, D, T>(deserializer: D) -> Result<T, D::Error>
where
    D: serde::Deserializer<'de>,
    T: Default + Deserialize<'de>,
{
    Ok(Option::<T>::deserialize(deserializer)?.unwrap_or_default())
}

/// `T`'s name without its module path, for error messages.
fn short_type_name<T>() -> &'static str {
    let name = std::any::type_name::<T>();
    let base = name.split('<').next().unwrap_or(name);
    base.rsplit("::").next().unwrap_or(base)
}

/// A Python value built from dicts (string keys), lists, tuples, strings,
/// numbers, booleans and `None`, as a schema `Value`.
pub(crate) fn pyobject_to_value(obj: &Bound<'_, PyAny>) -> PyResult<Value> {
    if obj.is_none() {
        return Ok(Value::Null);
    }
    // `bool` first: it is a subclass of `int`.
    if let Ok(flag) = obj.cast::<PyBool>() {
        return Ok(Value::Bool(flag.is_true()));
    }
    if obj.is_instance_of::<PyInt>() {
        return match obj.extract::<i64>() {
            Ok(int) => Ok(int.into()),
            Err(_) => Ok(obj.extract::<u64>()?.into()),
        };
    }
    if let Ok(float) = obj.cast::<PyFloat>() {
        return Ok(serde_json::Number::from_f64(float.value()).map_or(Value::Null, Value::Number));
    }
    if let Ok(text) = obj.cast::<PyString>() {
        return Ok(Value::String(text.to_cow()?.into_owned()));
    }
    if let Ok(dict) = obj.cast::<PyDict>() {
        let mut map = serde_json::Map::with_capacity(dict.len());
        for (key, item) in dict.iter() {
            let key = key
                .cast::<PyString>()
                .map_err(|_| config_err(format!("a non-string key in an argument: {key}")))?;
            map.insert(key.to_cow()?.into_owned(), pyobject_to_value(&item)?);
        }
        return Ok(Value::Object(map));
    }
    if obj.is_instance_of::<PyList>() || obj.is_instance_of::<PyTuple>() {
        return obj
            .try_iter()?
            .map(|item| pyobject_to_value(&item?))
            .collect::<PyResult<Vec<_>>>()
            .map(Value::Array);
    }
    Err(config_err(format!(
        "unsupported argument value of type {}",
        obj.get_type().name()?
    )))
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
    fn rpc_values_are_the_numeric_words() {
        // As grammers hands them over: first digit run as the value, its
        // `_<digits>` word removed from the id when it was one.
        let split = |name: &str, value| rpc_name_and_value(name, value);
        assert_eq!(
            split("FLOOD_WAIT", Some(30)),
            ("FLOOD_WAIT".into(), Some(30))
        );
        assert_eq!(
            split("PEER_ID_INVALID", None),
            ("PEER_ID_INVALID".into(), None)
        );
        assert_eq!(
            split("2FA_CONFIRM_WAIT_604800", Some(2)),
            ("2FA_CONFIRM_WAIT".into(), Some(604800))
        );
        assert_eq!(
            split("MD5_CHECKSUM_INVALID", Some(5)),
            ("MD5_CHECKSUM_INVALID".into(), None)
        );
        assert_eq!(
            split("SHA256_HASH_INVALID", Some(256)),
            ("SHA256_HASH_INVALID".into(), None)
        );
        assert_eq!(
            split("AUTH_TOKEN_INVALID2", Some(2)),
            ("AUTH_TOKEN_INVALID2".into(), None)
        );
    }

    #[test]
    fn rpc_payloads_carry_pyrogram_names_and_values() {
        let payload = |message: &str| {
            rpc_payload(&grammers_client::sender::RpcError::from(
                grammers_tl_types::types::RpcError {
                    error_code: 420,
                    error_message: message.into(),
                },
            ))
        };
        let wait = payload("2FA_CONFIRM_WAIT_604800");
        assert_eq!(wait["name"], "2FA_CONFIRM_WAIT");
        assert_eq!(wait["value"], 604800);
        let flood = payload("FLOOD_WAIT_30");
        assert_eq!(flood["name"], "FLOOD_WAIT");
        assert_eq!(flood["value"], 30);
        let md5 = payload("MD5_CHECKSUM_INVALID");
        assert_eq!(md5["name"], "MD5_CHECKSUM_INVALID");
        assert_eq!(md5["value"], Value::Null);
    }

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

    /// Runs `code` and converts the value it leaves in `value`.
    fn convert(code: &str) -> PyResult<Value> {
        Python::initialize();
        Python::attach(|py| {
            let code = std::ffi::CString::new(code).unwrap();
            let locals = pyo3::types::PyDict::new(py);
            py.run(&code, None, Some(&locals))?;
            pyobject_to_value(&locals.get_item("value")?.unwrap())
        })
    }

    #[test]
    fn python_arguments_become_schema_values() {
        assert_eq!(
            convert("value = {'a': [1, True, None, 'x', 1.5], 'b': (2,), 'c': 2**63}").unwrap(),
            json!({"a": [1, true, null, "x", 1.5], "b": [2], "c": 9_223_372_036_854_775_808_u64})
        );
        assert!(convert("value = {1: 'non-string key'}").is_err());
        assert!(convert("value = object()").is_err());
    }

    #[test]
    fn typed_arguments_name_their_type_when_malformed() {
        #[derive(serde::Deserialize)]
        struct Point {
            x: i32,
        }
        Python::initialize();
        Python::attach(|py| {
            let good = pyo3::types::PyDict::new(py);
            good.set_item("x", 3).unwrap();
            assert_eq!(good.extract::<Arg<Point>>().unwrap().0.x, 3);
            let bad = pyo3::types::PyDict::new(py);
            bad.set_item("x", "three").unwrap();
            let Err(error) = bad.extract::<Arg<Point>>() else {
                panic!("a string x was accepted");
            };
            let error = error.to_string();
            assert!(error.contains("invalid Point"), "{error}");
        });
    }
}
