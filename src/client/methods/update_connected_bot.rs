use super::*;

#[pymethods]
impl PyClient {
    /// Connect the bot `bot_id` to the business account, or change the
    /// chats it manages (`recipients`) and its `rights`; with `deleted`
    /// disconnect it (`account.updateConnectedBot`).
    #[pyo3(signature = (bot_id, recipients: "dict[str, Any]", rights: "dict[str, Any] | None" = None, deleted = false))]
    async fn update_connected_bot(
        &self,
        bot_id: i64,
        recipients: Arg<BusinessRecipientsArg>,
        rights: Option<Arg<BusinessBotRightsArg>>,
        deleted: bool,
    ) -> PyResult<bool> {
        let Arg(recipients) = recipients;
        let rights = rights.map(|Arg(rights)| rights.rights());
        self.run(move |ctx| async move {
            let bot = ctx.peer_ref(bot_id).await?.into();
            let recipients = recipients.bot_input(&ctx).await?;
            ctx.invoke_updates(&tl::functions::account::UpdateConnectedBot {
                deleted,
                rights,
                bot,
                recipients,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
