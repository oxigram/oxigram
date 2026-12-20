use super::*;
use crate::convert::raw_user_json;

#[pymethods]
impl PyClient {
    /// Who may use a bot the account manages (`bots.getAccessSettings`), as
    /// schema `{is_access_restricted, added_users}`.
    #[pyo3(signature = (user_id))]
    async fn get_bot_access_settings(&self, user_id: i64) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let bot = ctx.peer_ref(user_id).await?;
            let tl::enums::bots::AccessSettings::Settings(settings) = ctx
                .invoke(&tl::functions::bots::GetAccessSettings { bot: bot.into() })
                .await?;
            let users = settings.add_users.unwrap_or_default();
            let added_users: Vec<Value> = users.iter().map(raw_user_json).collect();
            ctx.ingest_wire(users, Vec::new()).await;
            Ok(Schema(json!({
                "is_access_restricted": settings.restricted,
                "added_users": added_users,
            })))
        })
        .await
    }
}
