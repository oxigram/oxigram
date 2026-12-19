use super::*;

#[pymethods]
impl PyClient {
    /// Leave a group or channel; for a basic group `delete` also clears the
    /// dialog's history. A user raises `ValueError`.
    #[pyo3(signature = (chat_id, delete = false))]
    async fn leave_chat(&self, chat_id: i64, delete: bool) -> PyResult<()> {
        self.run(move |ctx| async move {
            let peer_ref = ctx.group_ref(chat_id).await?;
            if peer_ref.id.kind() == PeerKind::Channel {
                ctx.invoke_updates(&tl::functions::channels::LeaveChannel {
                    channel: peer_ref.into(),
                })
                .await?;
                return Ok(());
            }
            ctx.invoke_updates(&tl::functions::messages::DeleteChatUser {
                revoke_history: false,
                chat_id: peer_ref.into(),
                user_id: tl::enums::InputUser::UserSelf,
            })
            .await?;
            if delete {
                ctx.invoke(&tl::functions::messages::DeleteHistory {
                    just_clear: false,
                    revoke: false,
                    peer: peer_ref.into(),
                    max_id: 0,
                    min_date: None,
                    max_date: None,
                })
                .await?;
            }
            Ok(())
        })
        .await
    }
}
