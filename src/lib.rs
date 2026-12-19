//! `oxigram._oxigram` — the native MTProto engine (PyO3 module).

mod client;
mod command;
mod convert;
mod file_id;
mod migration;
mod runtime;

use pyo3::exceptions::PyException;
use pyo3::prelude::*;
use serde_json::{json, Value};

// Base exception for everything raised by the core. The message is always a
// JSON payload (`{"kind", "message", "code", "name", "value"}`) which the
// Python layer maps onto the Pyrogram-compatible error hierarchy.
//
// Defined as a `#[pyclass]` extending `PyException` (rather than via
// `create_exception!`) so that `experimental-inspect` generates a fragment for
// it and the generated `_oxigram.pyi` keeps `class OxigramError(Exception)`.
#[pyclass(module = "_oxigram", extends = PyException)]
struct OxigramError {
    /// JSON payload; `str(e)` (what the Python layer parses) returns it.
    #[pyo3(get)]
    payload: String,
}

#[pymethods]
impl OxigramError {
    #[new]
    fn new(payload: String) -> Self {
        Self { payload }
    }

    fn __str__(&self) -> String {
        self.payload.clone()
    }
}

// Declarative module form (instead of a `fn(m: &Bound<'_, PyModule>)` body):
// `experimental-inspect` can only introspect modules declared this way, which
// is what lets `maturin generate-stubs` produce `_oxigram.pyi` from this code.
#[pymodule]
mod _oxigram {
    use super::convert;
    use pyo3::prelude::*;
    use std::sync::OnceLock;

    #[pymodule_export]
    use super::OxigramError;

    #[pymodule_export]
    use super::client::PyClient;

    #[pymodule_export]
    use super::migration::build_session;

    #[pymodule_export]
    use super::command::parse_command;

    #[pymodule_export]
    const CORE_VERSION: &str = env!("CARGO_PKG_VERSION");

    #[pymodule_export]
    const SCHEMA_VERSION: i32 = convert::SCHEMA_VERSION;

    /// The MTProto layer of the bundled grammers schema — what
    /// `pyrogram.raw.all.layer` / `hydrogram.raw.all.layer` report.
    #[pymodule_export]
    const LAYER: i32 = grammers_tl_types::LAYER;

    /// The whole bundled TL schema (grammers' `tl/api.tl`, layer `LAYER`) as
    /// one JSON document — the raw-TL escape hatch's backbone. The
    /// Python layer builds its `raw` types from it: every constructor with
    /// its id, namespace, parameters (types and flag slots) and
    /// type-of/constructor-of category, exactly what serializing and
    /// deserializing raw objects needs.
    ///
    /// The parse happens once and is cached for the process lifetime.
    #[pyfunction]
    fn tl_schema() -> &'static str {
        static SCHEMA: OnceLock<String> = OnceLock::new();
        SCHEMA.get_or_init(super::build_tl_schema)
    }
}

/// The bundled API and MTProto schemas (the full layer Pyrogram's `raw`
/// exposes) as the JSON `tl_schema` serves.
fn build_tl_schema() -> String {
    use grammers_tl_parser::tl::{Category, ParameterType};

    let mut constructors = Vec::new();
    for definition in tl_definitions() {
        let params: Vec<Value> = definition
            .params
            .iter()
            .map(|param| {
                let (ty, flag) = match &param.ty {
                    // The `flags:#` word itself: its value is computed on
                    // serialization from the optional params that use it.
                    ParameterType::Flags => ("#".to_string(), None),
                    ParameterType::Normal { ty, flag } => (
                        ty.to_string(),
                        flag.as_ref().map(|f| json!([f.name, f.index])),
                    ),
                };
                json!({"name": param.name, "ty": ty, "flag": flag})
            })
            .collect();
        let category = match definition.category {
            Category::Functions => "functions",
            Category::Types => "types",
        };
        constructors.push(json!({
            "id": definition.id,
            "ns": definition.namespace,
            "name": definition.name,
            "full": definition.full_name(),
            "cat": category,
            "ty": definition.ty.to_string(),
            "params": params,
        }));
    }
    json!({"layer": grammers_tl_types::LAYER, "constructors": constructors}).to_string()
}

/// Every definition of the bundled schemas. The parser reports the built-in
/// types (`int`, `vector`, …) as not implemented; those are the only lines
/// skipped (see the test below).
fn tl_definitions() -> impl Iterator<Item = grammers_tl_parser::tl::Definition> {
    [include_str!("tl/api.tl"), include_str!("tl/mtproto.tl")]
        .into_iter()
        .flat_map(grammers_tl_parser::parse_tl_file)
        .filter_map(Result::ok)
}

#[cfg(test)]
mod tests {
    use grammers_tl_parser::errors::ParseError;

    /// Only the built-in type lines fail to parse, so skipping errors drops
    /// no constructor.
    #[test]
    fn the_bundled_schema_parses_except_for_builtins() {
        for file in [include_str!("tl/api.tl"), include_str!("tl/mtproto.tl")] {
            for definition in grammers_tl_parser::parse_tl_file(file) {
                if let Err(error) = definition {
                    assert!(matches!(error, ParseError::NotImplemented), "{error:?}");
                }
            }
        }
    }
}
