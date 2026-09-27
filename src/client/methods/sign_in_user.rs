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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<Value> = handle
            .spawn(async move {
                match client
                    .invoke(&tl::functions::auth::SignIn {
                        phone_number,
                        phone_code_hash,
                        phone_code: Some(phone_code),
                        email_verification: None,
                    })
                    .await
                {
                    Ok(tl::enums::auth::Authorization::Authorization(auth)) => {
                        let (user, refs) =
                            complete_user_login(&client, &session, &peers_full, auth.user).await?;
                        let _ = refs;
                        Ok(json!({"status": "signed_in", "user": user}))
                    }
                    Ok(tl::enums::auth::Authorization::SignUpRequired(signup)) => {
                        // The terms ride along for the caller to accept;
                        // their absence is Pyrogram's `False`.
                        let terms = signup.terms_of_service.map(|terms| {
                            let tl::enums::help::TermsOfService::Service(terms) = terms;
                            let tl::enums::DataJson::Json(id) = terms.id;
                            json!({"id": id.data, "text": terms.text})
                        });
                        Ok(json!({"status": "sign_up_required", "terms": terms}))
                    }
                    // 2FA: surface as the RPC error it is — the Python
                    // layer maps it to `SessionPasswordNeeded`, and
                    // `check_password` continues the flow.
                    Err(e) => Err(invocation_payload(&e)),
                }
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err).map(|v| v.to_string())
    }
}
