//! `oxigram._oxigram` — the native MTProto engine (PyO3 module).

mod client;
mod convert;
mod migration;
mod runtime;

use pyo3::create_exception;
use pyo3::prelude::*;

// Base exception for everything raised by the core. The message is always a
// JSON payload (`{"kind", "message", "code", "name", "value"}`) which the
// Python layer maps onto the Pyrogram-compatible error hierarchy.
create_exception!(_oxigram, OxigramError, pyo3::exceptions::PyException);

#[pymodule]
fn _oxigram(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<client::PyClient>()?;
    m.add("OxigramError", m.py().get_type::<OxigramError>())?;
    m.add("CORE_VERSION", env!("CARGO_PKG_VERSION"))?;
    m.add("SCHEMA_VERSION", convert::SCHEMA_VERSION)?;
    m.add_function(wrap_pyfunction!(migration::build_session, m)?)?;
    Ok(())
}
