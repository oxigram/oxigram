use super::*;

#[pymethods]
impl PyClient {
    /// Promote or demote a member. `privileges` is a pyrogram
    /// `ChatPrivileges` object (all false == demote).
    #[pyo3(signature = (chat_id, user_id, privileges: "dict[str, Any]"))]
    async fn promote_chat_member(
        &self,
        chat_id: i64,
        user_id: i64,
        privileges: Arg<Privileges>,
    ) -> PyResult<()> {
        let Arg(privileges) = privileges;
        self.run(move |ctx| async move {
            let chat_ref = ctx.peer_ref(chat_id).await?;
            let user_ref = ctx.peer_ref(user_id).await?;
            let rights = admin_rights_from_privileges(&privileges);

            edit_admin_raw(&ctx, chat_ref, user_ref, rights).await
        })
        .await
    }
}
