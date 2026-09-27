//! `PyClient::get_users` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Fetch one or more users by marked id; returns a JSON array of `user`.
    async fn get_users(&self, user_ids: Vec<i64>) -> PyResult<String> {
        let client = self.client.clone();
        let session = Arc::clone(&self.session);
        let peers_full = Arc::clone(&self.peers_full);
        let cached: Vec<Option<PeerRef>> = user_ids.iter().map(|id| self.cached(*id)).collect();

        let handle = runtime().handle().clone();
        let result: CoreResult<Value> = handle
            .spawn(async move {
                let mut users = Vec::with_capacity(user_ids.len());
                for (id, cached) in user_ids.iter().zip(cached) {
                    let peer_ref = match cached {
                        Some(peer_ref) => peer_ref,
                        None => PeerId::from_bot_api_dialog_id(*id)
                            .ok_or_else(|| err_payload("config", format!("invalid user id: {id}")))?
                            .to_ambient_ref(),
                    };
                    let peer = resolve_peer_raw(&client, &session, &peers_full, peer_ref)
                        .await?
                        .ok_or_else(peer_id_invalid)?;
                    users.push(match peer {
                        Peer::User(user) => user_json(&user),
                        _ => Value::Null,
                    });
                }
                Ok(Value::Array(users))
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err).map(|v| v.to_string())
    }
}
