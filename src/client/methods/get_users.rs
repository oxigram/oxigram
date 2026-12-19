//! `PyClient::get_users` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Fetch one or more users by marked id; returns a JSON array of `user`.
    async fn get_users(&self, user_ids: Vec<i64>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let mut users = Vec::with_capacity(user_ids.len());
            for id in user_ids {
                let peer_ref = match ctx.cached_ref(id) {
                    Some(peer_ref) => peer_ref,
                    None => PeerId::from_bot_api_dialog_id(id)
                        .ok_or_else(|| err_payload("config", format!("invalid user id: {id}")))?
                        .to_ambient_ref(),
                };
                let peer = ctx
                    .resolve_peer_raw(peer_ref)
                    .await?
                    .ok_or_else(peer_id_invalid)?;
                users.push(match peer {
                    Peer::User(user) => user_json(&user),
                    _ => Value::Null,
                });
            }
            Ok(Value::Array(users).to_string())
        })
        .await
    }
}
