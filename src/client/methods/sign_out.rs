//! `PyClient::sign_out` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Log out of the current account (raw `auth.logOut`); the session file
    /// is removed by the Python layer, like Pyrogram's `log_out`.
    async fn sign_out(&self) -> PyResult<()> {
        self.run(|ctx| async move {
            ctx.client
                .sign_out()
                .await
                .map(|_| ())
                .map_err(|e| invocation_payload(&e))
        })
        .await
    }
}
