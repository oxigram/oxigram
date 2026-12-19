//! `PyClient::sign_in_user` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Submit the login code — raw `auth.signIn`. Returns a JSON envelope:
    /// `{"status": "signed_in", "user": {…}}` on success,
    /// `{"status": "sign_up_required", "terms": {…}|null}` when the account
    /// does not exist yet (Pyrogram returns the `TermsOfService` or
    /// `False` for exactly this case). A 2FA-protected account raises the
    /// `SESSION_PASSWORD_NEEDED` RPC error — answer it with
    /// `check_password`.
    async fn sign_in_user(
        &self,
        phone_number: String,
        phone_code_hash: String,
        phone_code: String,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let envelope = match ctx
                .client
                .invoke(&tl::functions::auth::SignIn {
                    phone_number,
                    phone_code_hash,
                    phone_code: Some(phone_code),
                    email_verification: None,
                })
                .await
            {
                Ok(tl::enums::auth::Authorization::Authorization(auth)) => {
                    let user = complete_user_login(&ctx, auth.user).await?;
                    json!({"status": "signed_in", "user": user})
                }
                Ok(tl::enums::auth::Authorization::SignUpRequired(signup)) => {
                    // The terms ride along for the caller to accept; their
                    // absence is Pyrogram's `False`.
                    let terms = signup.terms_of_service.map(|terms| {
                        let tl::enums::help::TermsOfService::Service(terms) = terms;
                        let tl::enums::DataJson::Json(id) = terms.id;
                        json!({"id": id.data, "text": terms.text})
                    });
                    json!({"status": "sign_up_required", "terms": terms})
                }
                // 2FA: surface as the RPC error it is — the Python layer
                // maps it to `SessionPasswordNeeded`, and `check_password`
                // continues the flow.
                Err(e) => return Err(invocation_payload(&e)),
            };
            Ok(envelope.to_string())
        })
        .await
    }
}
