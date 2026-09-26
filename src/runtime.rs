//! Process-wide tokio runtime owned by the native module.
//!
//! One multi-threaded runtime is created lazily on the first client and shared
//! by every client afterwards. The `SenderPoolRunner` of each client is spawned
//! onto this runtime, and every Python-originated blocking call drives its
//! future through `Runtime::block_on` from the calling (executor) thread while
//! the GIL is detached (see `client.rs`).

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
