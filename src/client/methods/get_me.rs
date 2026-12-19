//! `PyClient::get_me` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// User JSON for the logged-in account.
    ///
    /// Raw `users.getUsers` with `inputUserSelf` — the same request
    /// grammers' `get_me` makes — with the full wire user kept.
    async fn get_me(&self) -> PyResult<String> {
        self.run(|ctx| async move {
            let users = ctx
                .client
                .invoke(&tl::functions::users::GetUsers {
                    id: vec![tl::enums::InputUser::UserSelf],
                })
                .await
                .map_err(|e| invocation_payload(&e))?;
            let raw = users
                .into_iter()
                .next()
                .ok_or_else(|| err_payload("other", "users.getUsers returned no self user"))?;
            let user = User::from_raw(&ctx.client, raw);

            // The self peer makes sends to "me" (Saved Messages)
            // self-contained too.
            ctx.ingest_peers(&[Peer::User(user.clone())]).await;
            Ok(user_json(&user).to_string())
        })
        .await
    }
}
