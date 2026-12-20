use super::*;

#[pymethods]
impl PyClient {
    /// Let only the users `added_user_ids` (and the owner) use a bot the
    /// account manages, or with `restricted` false everyone
    /// (`bots.editAccessSettings`).
    #[pyo3(signature = (user_id, restricted, added_user_ids = None))]
    async fn edit_bot_access_settings(
        &self,
        user_id: i64,
        restricted: bool,
        added_user_ids: Option<Vec<i64>>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let bot = ctx.peer_ref(user_id).await?;
            let add_users = match added_user_ids.filter(|_| restricted) {
                Some(ids) => {
                    let mut users = Vec::with_capacity(ids.len());
                    for id in ids {
                        users.push(ctx.peer_ref(id).await?.into());
                    }
                    Some(users)
                }
                None => None,
            };
            ctx.invoke(&tl::functions::bots::EditAccessSettings {
                restricted,
                bot: bot.into(),
                add_users,
            })
            .await
        })
        .await
    }
}
