use super::*;

#[pymethods]
impl PyClient {
    /// Set the admin rights the bot suggests when added to groups, or with
    /// `for_channels` to channels (`privileges_json` is a pyrogram
    /// `ChatPrivileges` object).
    #[pyo3(signature = (privileges_json, for_channels = false))]
    async fn set_bot_default_privileges(
        &self,
        privileges_json: String,
        for_channels: bool,
    ) -> PyResult<bool> {
        let privileges: Value = serde_json::from_str(&privileges_json)
            .map_err(|e| config_err(format!("invalid chat privileges: {e}")))?;
        self.run(move |ctx| async move {
            let admin_rights =
                tl::enums::ChatAdminRights::Rights(admin_rights_from_privileges(&privileges));
            if for_channels {
                ctx.invoke(&tl::functions::bots::SetBotBroadcastDefaultAdminRights { admin_rights })
                    .await
            } else {
                ctx.invoke(&tl::functions::bots::SetBotGroupDefaultAdminRights { admin_rights })
                    .await
            }
        })
        .await
    }
}
