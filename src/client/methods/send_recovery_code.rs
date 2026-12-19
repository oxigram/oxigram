use super::*;

#[pymethods]
impl PyClient {
    /// E-mail a 2FA recovery code; returns the e-mail address pattern it
    /// went to.
    async fn send_recovery_code(&self) -> PyResult<String> {
        self.run(move |ctx| async move {
            let tl::enums::auth::PasswordRecovery::Recovery(recovery) = ctx
                .invoke(&tl::functions::auth::RequestPasswordRecovery {})
                .await?;
            Ok(recovery.email_pattern)
        })
        .await
    }
}
