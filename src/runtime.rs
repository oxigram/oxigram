//! The process-wide multi-threaded tokio runtime, created on first use and
//! shared by every client: their sender pools and RPC calls run on it.

use std::sync::OnceLock;
use tokio::runtime::Runtime;

static RUNTIME: OnceLock<Runtime> = OnceLock::new();

pub fn runtime() -> &'static Runtime {
    RUNTIME.get_or_init(|| {
        tokio::runtime::Builder::new_multi_thread()
            .enable_all()
            .build()
            .expect("failed to build the oxigram tokio runtime")
    })
}
