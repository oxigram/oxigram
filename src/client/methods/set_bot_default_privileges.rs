use super::*;

#[pymethods]
impl PyClient {
    /// Set the admin rights the bot suggests when added to groups, or with
    /// `for_channels` to channels (`privileges` is a pyrogram
    /// `ChatPrivileges` object).
    #[pyo3(signature = (privileges: "dict[str, Any]", for_channels = false))]
    async fn set_bot_default_privileges(
        &self,
        privileges: Arg<Privileges>,
        for_channels: bool,
    ) -> PyResult<bool> {
        let Arg(privileges) = privileges;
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
