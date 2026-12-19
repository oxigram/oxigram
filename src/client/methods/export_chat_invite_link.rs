use super::*;

#[pymethods]
impl PyClient {
    /// Replace a chat's primary invite link with a new one, revoking the
    /// old; returns the new link.
    #[pyo3(signature = (chat_id))]
    async fn export_chat_invite_link(&self, chat_id: i64) -> PyResult<String> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.peer_ref(chat_id).await?;
            let invite = ctx
                .invoke(&tl::functions::messages::ExportChatInvite {
                    legacy_revoke_permanent: true,
                    request_needed: false,
                    peer: peer_ref.into(),
                    expire_date: None,
                    usage_limit: None,
                    title: None,
                    subscription_pricing: None,
                })
                .await?;
            match invite {
                tl::enums::ExportedChatInvite::ChatInviteExported(invite) => Ok(invite.link),
                _ => Err(err_payload(
                    "other",
                    "Telegram answered with no invite link",
                )),
            }
        })
        .await
    }
}
