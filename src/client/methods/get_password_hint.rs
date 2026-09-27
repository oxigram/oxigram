//! `PyClient::get_password_hint` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// The hint of the pending 2FA password, if any.
    async fn get_password_hint(&self) -> PyResult<Option<String>> {
        let client = self.client.clone();
        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                let info: tl::types::account::Password = client
                    .invoke(&tl::functions::account::GetPassword {})
                    .await
                    .map_err(|e| invocation_payload(&e))?
                    .into();
                Ok::<_, Value>(info.hint)
            })
            .await
            .map_err(native_task_panic)?
            .map_err(to_py_err)
    }
}
