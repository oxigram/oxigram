//! `PyClient::send_code` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Request the login code for a user account — raw `auth.sendCode`, the
    /// classic phone flow Pyrogram 2.0.106 uses (no QR/login-token flow).
    /// Returns a `sent_code` JSON: `{"phone_code_hash", "type", "timeout"}`.
    ///
    /// The 303 `PHONE_MIGRATE_X` migration (reconnect on the phone's home
    /// DC, export auth, retry) is replicated from grammers' own
    /// `request_login_code` — its `LoginToken` keeps the code hash
    /// crate-private, and Pyrogram's `sign_in(phone, hash, code)` surface
    /// needs the hash in the open.
    async fn send_code(&self, phone_number: String) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let handle = self.handle.clone();
        let api_hash = self.api_hash.clone();
        let api_id = self.api_id;

        let handle_rt = runtime().handle().clone();
        let result: CoreResult<Value> = handle_rt
            .spawn(async move {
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

                let sent_code: tl::types::auth::SentCode = match client.invoke(&request).await {
                    Ok(tl::enums::auth::SentCode::Code(code)) => code,
                    Err(InvocationError::Rpc(err)) if err.code == 303 => {
                        // The phone lives in another DC: reconnect there
                        // (exporting the auth) and retry once — the same
                        // dance grammers' login does.
                        let old_dc_id = session
                            .home_dc_id()
                            .map_err(|e| err_payload("session", e.to_string()))?;
                        let new_dc_id = err.value.unwrap_or_default() as i32;
                        handle.disconnect_from_dc(old_dc_id);
                        session
                            .set_home_dc_id(new_dc_id)
                            .await
                            .map_err(|e| err_payload("session", e.to_string()))?;
                        match client.invoke(&request).await {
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
                }))
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err).map(|v| v.to_string())
    }
}
