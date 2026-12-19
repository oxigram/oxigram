use super::*;

#[pymethods]
impl PyClient {
    /// Log out of the current account; the Python layer removes the session
    /// file.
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
