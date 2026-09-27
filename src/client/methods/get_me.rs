//! `PyClient::get_me` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// User JSON for the logged-in account.
    ///
    /// Raw `users.getUsers` with `inputUserSelf` — the same request
    /// grammers' `get_me` makes — with the full wire user kept.
    async fn get_me(&self) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let handle = runtime().handle().clone();
        let result: CoreResult<(Value, PeerRefs)> = handle
            .spawn(async move {
                let users = client
                    .invoke(&tl::functions::users::GetUsers {
                        id: vec![tl::enums::InputUser::UserSelf],
                    })
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                let raw = users
                    .into_iter()
                    .next()
                    .ok_or_else(|| err_payload("other", "users.getUsers returned no self user"))?;
                let user = User::from_raw(&client, raw);

                // The self peer makes sends to "me" (Saved Messages)
                // self-contained too.
                let refs = ingest_peers(&session, &peers_full, &[Peer::User(user.clone())]).await;
                Ok((user_json(&user), refs))
            })
            .await
            .map_err(native_task_panic)?;

        let (me, refs) = result.map_err(to_py_err)?;
        self.cache_extend(refs);
        Ok(me.to_string())
    }
}
