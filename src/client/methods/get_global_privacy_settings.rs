use super::*;

#[pymethods]
impl PyClient {
    /// The account's global privacy settings as schema
    /// `global_privacy_settings` (`account.getGlobalPrivacySettings`).
    async fn get_global_privacy_settings(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let settings = ctx
                .invoke(&tl::functions::account::GetGlobalPrivacySettings {})
                .await?;
            Ok(global_privacy_settings_json(&settings).into())
        })
        .await
    }
}
