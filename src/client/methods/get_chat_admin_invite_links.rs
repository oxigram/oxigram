use super::*;

#[pymethods]
impl PyClient {
    /// One page of the invite links an admin made in a chat, as
    /// `{"count", "invite_links"}` JSON. The next page starts after the
    /// previous page's last link (its date and URL).
    #[pyo3(signature = (chat_id, admin_id, revoked = false, limit = 100, offset_date = None, offset_link = None))]
    #[allow(clippy::too_many_arguments)]
    async fn get_chat_admin_invite_links(
        &self,
        chat_id: i64,
        admin_id: i64,
        revoked: bool,
        limit: i32,
        offset_date: Option<i32>,
        offset_link: Option<String>,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let admin_ref = ctx.peer_ref(admin_id).await?;
            let tl::enums::messages::ExportedChatInvites::Invites(reply) = ctx
                .invoke(&tl::functions::messages::GetExportedChatInvites {
                    revoked,
                    peer: peer_ref.into(),
                    admin_id: admin_ref.into(),
                    offset_date,
                    offset_link,
                    limit,
                })
                .await?;
            ctx.ingest_wire(reply.users.clone(), Vec::new()).await;
            let links: Vec<Value> = reply
                .invites
                .iter()
                .filter_map(|invite| invite_link_json(invite, Some(&reply.users)))
                .collect();
            Ok(json!({"count": reply.count, "invite_links": links}).to_string())
        })
        .await
    }
}
