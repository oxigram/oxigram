use super::*;

#[pymethods]
impl PyClient {
    /// Set the custom title of a supergroup owner or administrator, keeping
    /// their rights; anyone else raises `ValueError`.
    #[pyo3(signature = (chat_id, user_id, title))]
    async fn set_administrator_title(
        &self,
        chat_id: i64,
        user_id: i64,
        title: String,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.channel_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let tl::enums::channels::ChannelParticipant::Participant(reply) = ctx
                .invoke(&tl::functions::channels::GetParticipant {
                    channel: chat_ref.into(),
                    participant: user_ref.into(),
                })
                .await?;
            ctx.ingest_wire(reply.users, reply.chats).await;
            let admin_rights = match reply.participant {
                tl::enums::ChannelParticipant::Creator(_) => {
                    tl::enums::ChatAdminRights::Rights(no_admin_rights())
                }
                tl::enums::ChannelParticipant::Admin(admin) => admin.admin_rights,
                _ => return Err(err_payload(
                    "value",
                    "Custom titles can only be applied to owners or administrators of supergroups",
                )),
            };
            ctx.invoke_updates(&tl::functions::channels::EditAdmin {
                channel: chat_ref.into(),
                user_id: user_ref.into(),
                admin_rights,
                rank: Some(title),
            })
            .await?;
            Ok(())
        })
        .await
    }
}
