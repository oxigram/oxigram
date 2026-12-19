use super::*;

#[pymethods]
impl PyClient {
    /// True if the session has a signed-in account, as its `sessions` row
    /// records (what Pyrogram's `connect` returns; no request is made).
    async fn is_authorized(&self) -> PyResult<bool> {
        Ok(self.session.is_authorized())
    }
}
