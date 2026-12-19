use super::*;

#[pymethods]
impl PyClient {
    /// Create a basic group with the given users. Returns it as `chat` JSON.
    #[pyo3(signature = (title, user_ids))]
    async fn create_group(&self, title: String, user_ids: Vec<i64>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let mut users = Vec::with_capacity(user_ids.len());
            for user_id in user_ids {
                users.push(tl::enums::InputUser::from(ctx.peer_ref(user_id).await?));
            }
            let tl::enums::messages::InvitedUsers::Users(invited) = ctx
                .invoke(&tl::functions::messages::CreateChat {
                    users,
                    title,
                    ttl_period: None,
                })
                .await?;
            Ok(ctx.updates_chat_json(&invited.updates).await?.to_string())
        })
        .await
    }
}
