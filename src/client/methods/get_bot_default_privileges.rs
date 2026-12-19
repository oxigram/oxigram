use super::*;

#[pymethods]
impl PyClient {
    /// The admin rights the bot suggests for groups (or channels), as
    /// `privileges` JSON, or `None` when none are set.
    #[pyo3(signature = (for_channels = false))]
    async fn get_bot_default_privileges(&self, for_channels: bool) -> PyResult<Option<String>> {
        self.run(move |ctx| async move {
            let tl::enums::users::UserFull::Full(full) = ctx
                .invoke(&tl::functions::users::GetFullUser {
                    id: tl::enums::InputUser::UserSelf,
                })
                .await?;
            let tl::enums::UserFull::Full(user) = full.full_user;
            let rights = if for_channels {
                user.bot_broadcast_admin_rights
            } else {
                user.bot_group_admin_rights
            };
            Ok(rights.map(|rights| admin_rights_json(&rights).to_string()))
        })
        .await
    }
}
