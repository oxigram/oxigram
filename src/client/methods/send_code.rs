use super::*;

#[pymethods]
impl PyClient {
    /// Request the login code for a user account (`auth.sendCode`).
    /// Returns `{"phone_code_hash", "type", "timeout"}` JSON.
    async fn send_code(&self, phone_number: String) -> PyResult<String> {
        // Not grammers' `request_login_code`: its `LoginToken` hides the code
        // hash, which Pyrogram's `sign_in(phone, hash, code)` needs.
        let handle = self.handle.clone();
        let api_hash = self.api_hash.clone();
        let api_id = self.api_id;

        self.run(move |ctx| async move {
            let request = tl::functions::auth::SendCode {
                phone_number: phone_number.clone(),
                api_id,
                api_hash,
                settings: tl::types::CodeSettings {
                    allow_flashcall: false,
                    current_number: false,
                    allow_app_hash: false,
                    allow_missed_call: false,
                    allow_firebase: false,
                    logout_tokens: None,
                    token: None,
                    app_sandbox: None,
                    unknown_number: false,
                }
                .into(),
            };

            let sent_code: tl::types::auth::SentCode = match ctx.client.invoke(&request).await {
                Ok(tl::enums::auth::SentCode::Code(code)) => code,
                Err(InvocationError::Rpc(err)) if err.code == 303 => {
                    // PHONE_MIGRATE_X: switch the home DC and retry once.
                    let old_dc_id = ctx
                        .session
                        .home_dc_id()
                        .map_err(|e| err_payload("session", e.to_string()))?;
                    let new_dc_id = err.value.unwrap_or_default() as i32;
                    handle.disconnect_from_dc(old_dc_id);
                    ctx.session
                        .set_home_dc_id(new_dc_id)
                        .await
                        .map_err(|e| err_payload("session", e.to_string()))?;
                    match ctx.client.invoke(&request).await {
                        Ok(tl::enums::auth::SentCode::Code(code)) => code,
                        Ok(_) => {
                            return Err(err_payload(
                                "other",
                                "already logged in while requesting a code",
                            ))
                        }
                        Err(e) => return Err(invocation_payload(&e)),
                    }
                }
                Ok(_) => {
                    return Err(err_payload(
                        "other",
                        "already logged in while requesting a code",
                    ))
                }
                Err(e) => return Err(invocation_payload(&e)),
            };

            Ok(json!({
                "phone_code_hash": sent_code.phone_code_hash,
                "type": sent_code_type(&sent_code.r#type),
                "timeout": sent_code.timeout,
            })
            .to_string())
        })
        .await
    }
}
