use super::*;

#[pymethods]
impl PyClient {
    /// The admins of a chat who made invite links, with their link counts,
    /// as a JSON array of `chat_admin_with_invite_links`.
    #[pyo3(signature = (chat_id))]
    async fn get_chat_admins_with_invite_links(&self, chat_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let tl::enums::messages::ChatAdminsWithInvites::Invites(reply) = ctx
                .invoke(&tl::functions::messages::GetAdminsWithInvites {
                    peer: peer_ref.into(),
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            let admins: Vec<Value> = reply
                .admins
                .iter()
                .map(|admin| admin_with_invites_json(admin, &reply.users))
                .collect();
            Ok(Value::from(admins).to_string())
        })
        .await
    }
}
