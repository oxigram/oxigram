use super::*;

#[pymethods]
impl PyClient {
    /// Turn on stealth mode (Premium): erase the account's views of the
    /// last 5 minutes (`past`) and hide those of the next 25 (`future`).
    /// Returns the mode as schema `stealth_mode` JSON.
    #[pyo3(signature = (past = true, future = true))]
    async fn activate_stealth_mode(&self, past: bool, future: bool) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let updates = ctx
                .invoke_updates(&tl::functions::stories::ActivateStealthMode { past, future })
                .await?;
            Ok(updates_stealth_mode_json(&updates).map(|mode| mode.to_string()))
        })
        .await
    }
}
