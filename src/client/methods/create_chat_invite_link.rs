use super::*;

#[pymethods]
impl PyClient {
    /// Create an additional invite link for a chat. Returns it as
    /// `chat_invite_link` JSON.
    #[pyo3(signature = (chat_id, name = None, expire_date = None, member_limit = None, creates_join_request = false))]
    async fn create_chat_invite_link(
        &self,
        chat_id: i64,
        name: Option<String>,
        expire_date: Option<i32>,
        member_limit: Option<i32>,
        creates_join_request: bool,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let invite = ctx
                .invoke(&tl::functions::messages::ExportChatInvite {
                    legacy_revoke_permanent: false,
                    request_needed: creates_join_request,
                    peer: peer_ref.into(),
                    expire_date,
                    usage_limit: member_limit,
                    title: name,
                    subscription_pricing: None,
                })
                .await?;
            invite_link_json(&invite, None)
                .map(|link| link.to_string())
                .ok_or_else(|| err_payload("other", "Telegram answered with no invite link"))
        })
        .await
    }
}
