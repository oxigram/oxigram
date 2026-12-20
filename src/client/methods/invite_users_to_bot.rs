use super::*;

#[pymethods]
impl PyClient {
    /// Invite `user_ids` to the private chat with `bot_id`, a bot the
    /// account owns (`messages.inviteUsersToBot`); the bot may then write
    /// to them.
    #[pyo3(signature = (bot_id, user_ids))]
    async fn invite_users_to_bot(&self, bot_id: i64, user_ids: Vec<i64>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let bot = ctx.peer_ref(bot_id).await?;
            let mut users = Vec::with_capacity(user_ids.len());
            for id in user_ids {
                users.push(ctx.peer_ref(id).await?.into());
            }
            ctx.invoke(&tl::functions::messages::InviteUsersToBot {
                bot: bot.into(),
                users,
            })
            .await
        })
        .await
    }
}
