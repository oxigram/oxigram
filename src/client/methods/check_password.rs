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
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);

        let handle = runtime().handle().clone();
        let result: CoreResult<Value> = handle
            .spawn(async move {
                let info = client
                    .invoke(&tl::functions::account::GetPassword {})
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let token = PasswordToken::new(info.into());

                match client.check_password(token, password.as_bytes()).await {
                    Ok(user) => {
                        let refs =
                            ingest_peers(&session, &peers_full, &[Peer::User(user.clone())]).await;
                        let _ = refs;
                        Ok(user_json(&user))
                    }
                    Err(grammers_client::client::SignInError::InvalidPassword(_)) => {
                        Err(rpc_payload_name(400, "PASSWORD_HASH_INVALID", None))
                    }
                    Err(grammers_client::client::SignInError::Other(e)) => {
                        Err(invocation_payload(&e))
                    }
                    Err(_) => Err(err_payload("other", "password check failed")),
                }
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err).map(|v| v.to_string())
    }
}
