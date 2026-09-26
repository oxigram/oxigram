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
}
