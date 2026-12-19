//! `PyClient::check_password` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Answer the 2FA password — grammers' `check_password` on a token
    /// built from a fresh raw `account.getPassword` (its SRP math is the
    /// one piece of 2FA worth keeping under one roof; the reply's user
    /// rides `complete_login` inside). A wrong password raises
    /// `PASSWORD_HASH_INVALID`, matching Pyrogram's `BadRequest`.
    async fn check_password(&self, password: String) -> PyResult<String> {
        self.run(move |ctx| async move {
            let info = ctx
                .client
                .invoke(&tl::functions::account::GetPassword {})
                .await
                .map_err(|e| invocation_payload(&e))?;
            let token = PasswordToken::new(info.into());

            match ctx.client.check_password(token, password.as_bytes()).await {
                Ok(user) => {
                    ctx.ingest_peers(&[Peer::User(user.clone())]).await;
                    Ok(user_json(&user).to_string())
                }
                Err(grammers_client::client::SignInError::InvalidPassword(_)) => {
                    Err(rpc_payload_name(400, "PASSWORD_HASH_INVALID", None))
                }
                Err(grammers_client::client::SignInError::Other(e)) => Err(invocation_payload(&e)),
                Err(_) => Err(err_payload("other", "password check failed")),
            }
        })
        .await
    }
}
