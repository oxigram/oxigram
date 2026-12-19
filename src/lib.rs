//! `oxigram._oxigram` — the native MTProto engine (PyO3 module).

mod client;
mod command;
mod convert;
mod file_id;
mod migration;
mod runtime;
mod srp;

use pyo3::exceptions::PyException;
use pyo3::prelude::*;
use serde_json::{json, Value};

// Base exception for everything raised by the core; its message is a JSON
// payload (see `client::bridge`) that the Python layer maps onto Pyrogram's
// error hierarchy.
//
// A `#[pyclass]` rather than `create_exception!` so that stub generation
// emits `class OxigramError(Exception)`.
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
    use super::srp::{srp_check_password, srp_new_password, srp_password_hash};

    #[pymodule_export]
    const CORE_VERSION: &str = env!("CARGO_PKG_VERSION");

    #[pymodule_export]
    const SCHEMA_VERSION: i32 = convert::SCHEMA_VERSION;

    /// The MTProto layer of the bundled grammers schema — what
    /// `pyrogram.raw.all.layer` / `hydrogram.raw.all.layer` report.
    #[pymodule_export]
    const LAYER: i32 = grammers_tl_types::LAYER;

    /// The bundled TL schema (API and MTProto, layer `LAYER`) as JSON: every
    /// constructor with its id, namespace, parameters and category. The
    /// Python layer builds its `raw` types from it. Parsed once per process.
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
                    ParameterType::Normal(normal) => (
                        normal.ty.to_string(),
                        normal.flag.as_ref().map(|f| json!([f.name, f.index])),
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
            // `[]` for the root namespace, else its dotted segments.
            "ns": definition
                .namespace()
                .map_or_else(Vec::new, |ns| ns.split('.').collect()),
            "name": definition.name(),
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
