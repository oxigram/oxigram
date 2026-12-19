use super::*;

#[pymethods]
impl PyClient {
    /// Add users to a group or channel. Basic groups take one user per
    /// request and show new members up to `forward_limit` old messages.
    #[pyo3(signature = (chat_id, user_ids, forward_limit = 100))]
    async fn add_chat_members(
        &self,
        chat_id: i64,
        user_ids: Vec<i64>,
        forward_limit: i32,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let chat_ref = ctx.group_ref(chat_id).await?;
            let mut users = Vec::with_capacity(user_ids.len());
            for user_id in user_ids {
                users.push(tl::enums::InputUser::from(ctx.peer_ref(user_id).await?));
            }
            let replies = if chat_ref.id.kind() == PeerKind::Chat {
                let mut replies = Vec::with_capacity(users.len());
                for user_id in users {
                    replies.push(
                        ctx.invoke(&tl::functions::messages::AddChatUser {
                            chat_id: chat_ref.into(),
                            user_id,
                            fwd_limit: forward_limit,
                        })
                        .await?,
                    );
                }
                replies
            } else {
                vec![
                    ctx.invoke(&tl::functions::channels::InviteToChannel {
                        channel: chat_ref.into(),
                        users,
                    })
                    .await?,
                ]
            };
            for tl::enums::messages::InvitedUsers::Users(invited) in replies {
                ctx.ingest_updates(&invited.updates).await;
            }
            Ok(())
        })
        .await
    }
}
