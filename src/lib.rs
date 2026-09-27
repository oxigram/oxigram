//! `oxigram._oxigram` — the native MTProto engine (PyO3 module).

mod client;
mod command;
mod convert;
mod file_id;
mod migration;
mod runtime;

use pyo3::exceptions::PyException;
use pyo3::prelude::*;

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
    use serde_json::json;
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
    /// one JSON document — the raw-TL escape hatch's backbone (M3). The
    /// Python layer builds its `raw` types from it: every constructor with
    /// its id, namespace, parameters (types and flag slots) and
    /// type-of/constructor-of category, exactly what serializing and
    /// deserializing raw objects needs.
    ///
    /// The parse happens once and is cached for the process lifetime.
    #[pyfunction]
    fn tl_schema() -> PyResult<String> {
        static SCHEMA: OnceLock<String> = OnceLock::new();
        Ok(SCHEMA
            .get_or_init(|| {
                use grammers_tl_parser::tl::{Category, ParameterType};

                let mut constructors = Vec::new();
                // The API schema and the MTProto schema (ping, resend, …)
                // together — the full layer Pyrogram's `raw` exposes.
                for file in [
                    include_str!("tl/api.tl"),
                    include_str!("tl/mtproto.tl"),
                ] {
                    for definition in grammers_tl_parser::parse_tl_file(file) {
                        let definition = match definition {
                            Ok(definition) => definition,
                            Err(_) => continue, // the parser skips lines it cannot read
                        };

                    let mut params = Vec::with_capacity(definition.params.len());
                    for param in &definition.params {
                        let (ty, flag) = match &param.ty {
                            // The `flags:#` word itself — its value is
                            // computed on serialization from the optional
                            // params that reference it.
                            ParameterType::Flags => ("#".to_string(), None),
                            ParameterType::Normal { ty, flag } => (
                                ty.to_string(),
                                flag.as_ref().map(|f| json!([f.name, f.index])),
                            ),
                        };
                        params.push(json!({
                            "name": param.name,
                            "ty": ty,
                            "flag": flag,
                        }));
                    }

                        constructors.push(json!({
                            "id": definition.id,
                            "ns": definition.namespace,
                            "name": definition.name,
                            "full": definition.full_name(),
                            "cat": if definition.category == Category::Functions { "functions" } else { "types" },
                            "ty": definition.ty.to_string(),
                            "params": params,
                        }));
                    }
                }

                json!({"layer": grammers_tl_types::LAYER, "constructors": constructors}).to_string()
            })
            .clone())
    }
}
