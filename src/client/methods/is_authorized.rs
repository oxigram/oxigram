use super::*;

#[pymethods]
impl PyClient {
    /// True if the session has a signed-in account.
    async fn is_authorized(&self) -> PyResult<bool> {
        self.run(|ctx| async move {
            ctx.client
                .is_authorized()
                .await
                .map_err(|e| invocation_payload(&e))
        })
        .await
    }
}
