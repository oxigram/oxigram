use super::*;

#[pymethods]
impl PyClient {
    /// User JSON for the logged-in account.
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

            // Cache the self peer so "me" (Saved Messages) resolves locally.
            ctx.ingest_peers(&[Peer::User(user.clone())]).await;
            Ok(user_json(&user).to_string())
        })
        .await
    }
}
