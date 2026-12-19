use super::*;

#[pymethods]
impl PyClient {
    /// The hint of the pending 2FA password, if any.
    async fn get_password_hint(&self) -> PyResult<Option<String>> {
        self.run(|ctx| async move {
            let info: tl::types::account::Password = ctx
                .client
                .invoke(&tl::functions::account::GetPassword {})
                .await
                .map_err(|e| invocation_payload(&e))?
                .into();
            Ok(info.hint)
        })
        .await
    }
}
