use super::*;

#[pymethods]
impl PyClient {
    /// Register a new account for a phone number whose code was sent.
    /// Returns the new user as `user` JSON.
    #[pyo3(signature = (phone_number, phone_code_hash, first_name, last_name = String::new()))]
    async fn sign_up(
        &self,
        phone_number: String,
        phone_code_hash: String,
        first_name: String,
        last_name: String,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            match ctx
                .invoke(&tl::functions::auth::SignUp {
                    no_joined_notifications: false,
                    phone_number,
                    phone_code_hash,
                    first_name,
                    last_name,
                })
                .await?
            {
                tl::enums::auth::Authorization::Authorization(auth) => {
                    Ok(complete_user_login(&ctx, auth.user).await?.to_string())
                }
                tl::enums::auth::Authorization::SignUpRequired(_) => {
                    Err(err_payload("other", "Telegram asked to sign up again"))
                }
            }
        })
        .await
    }
}
