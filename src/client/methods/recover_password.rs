use super::*;

#[pymethods]
impl PyClient {
    /// Sign in with the 2FA recovery code e-mailed by
    /// `send_recovery_code`. Returns the user as `user` JSON.
    #[pyo3(signature = (recovery_code))]
    async fn recover_password(&self, recovery_code: String) -> PyResult<String> {
        self.run(move |ctx| async move {
            match ctx
                .invoke(&tl::functions::auth::RecoverPassword {
                    code: recovery_code,
                    new_settings: None,
                })
                .await?
            {
                tl::enums::auth::Authorization::Authorization(auth) => {
                    Ok(complete_user_login(&ctx, auth.user).await?.to_string())
                }
                tl::enums::auth::Authorization::SignUpRequired(_) => Err(err_payload(
                    "other",
                    "the recovered account needs a sign-up",
                )),
            }
        })
        .await
    }
}
