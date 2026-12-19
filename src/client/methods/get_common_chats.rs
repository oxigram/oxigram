use super::*;

#[pymethods]
impl PyClient {
    /// The groups and channels the account shares with a user, as a JSON
    /// array of `chat`; anything but a user raises `ValueError`.
    #[pyo3(signature = (user_id))]
    async fn get_common_chats(&self, user_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let user_ref = ctx.peer_ref(user_id).await?;
            if user_ref.id.kind() != PeerKind::User {
                return Err(err_payload(
                    "value",
                    format!("The user_id \"{user_id}\" doesn't belong to a user"),
                ));
            }
            let chats = match ctx
                .invoke(&tl::functions::messages::GetCommonChats {
                    user_id: user_ref.into(),
                    max_id: 0,
                    limit: 100,
                })
                .await?
            {
                tl::enums::messages::Chats::Chats(c) => c.chats,
                tl::enums::messages::Chats::Slice(c) => c.chats,
            };
            let peers = ctx.ingest_wire(Vec::new(), chats).await;
            Ok(Value::from(peers.iter().map(peer_json).collect::<Vec<_>>()).to_string())
        })
        .await
    }
}
