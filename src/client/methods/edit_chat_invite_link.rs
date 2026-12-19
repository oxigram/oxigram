use super::*;

#[pymethods]
impl PyClient {
    /// Edit an invite link of a chat, or with `revoked` revoke it. Returns
    /// the resulting link (the replacement, for a revoked primary link) as
    /// `chat_invite_link` JSON.
    #[pyo3(signature = (chat_id, invite_link, name = None, expire_date = None, member_limit = None, creates_join_request = None, revoked = false))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_chat_invite_link(
        &self,
        chat_id: i64,
        invite_link: String,
        name: Option<String>,
        expire_date: Option<i32>,
        member_limit: Option<i32>,
        creates_join_request: Option<bool>,
        revoked: bool,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let reply = ctx
                .invoke(&tl::functions::messages::EditExportedChatInvite {
                    revoked,
                    peer: peer_ref.into(),
                    link: invite_link,
                    expire_date,
                    usage_limit: member_limit,
                    request_needed: creates_join_request,
                    title: name,
                })
                .await?;
            exported_invite_json(&reply)
                .map(|link| link.to_string())
                .ok_or_else(|| err_payload("other", "Telegram answered with no invite link"))
        })
        .await
    }
}
