use super::*;

#[pymethods]
impl PyClient {
    /// Submit the login code. Returns `{"status": "signed_in", "user": {…}}`
    /// or, for an unregistered number, `{"status": "sign_up_required",
    /// "terms": {…}|null}`. A 2FA-protected account raises
    /// `SESSION_PASSWORD_NEEDED`; continue with `check_password`.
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
                    let terms = signup.terms_of_service.map(|terms| {
                        let tl::enums::help::TermsOfService::Service(terms) = terms;
                        let tl::enums::DataJson::Json(id) = terms.id;
                        json!({
                            "id": id.data,
                            "text": terms.text,
                            "entities": entities_value(Some(&terms.entities)),
                        })
                    });
                    json!({"status": "sign_up_required", "terms": terms})
                }
                Err(e) => return Err(invocation_payload(&e)),
            };
            Ok(envelope.to_string())
        })
        .await
    }
}
