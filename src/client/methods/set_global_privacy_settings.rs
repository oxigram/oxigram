use super::*;

#[pymethods]
impl PyClient {
    /// Change some of the account's global privacy settings: the current
    /// ones are read and written back with only the given fields changed
    /// (`account.setGlobalPrivacySettings` replaces them whole). Returns
    /// the new settings as schema `global_privacy_settings`.
    #[pyo3(signature = (settings: "dict[str, Any]"))]
    async fn set_global_privacy_settings(
        &self,
        settings: Arg<GlobalPrivacyArg>,
    ) -> PyResult<Schema> {
        let Arg(changes) = settings;
        self.run(move |ctx| async move {
            let current = ctx
                .invoke(&tl::functions::account::GetGlobalPrivacySettings {})
                .await?;
            let settings = ctx
                .invoke(&tl::functions::account::SetGlobalPrivacySettings {
                    settings: changes.apply(current),
                })
                .await?;
            Ok(global_privacy_settings_json(&settings).into())
        })
        .await
    }
}
