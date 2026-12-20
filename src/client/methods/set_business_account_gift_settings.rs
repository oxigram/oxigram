use super::*;

#[pymethods]
impl PyClient {
    /// Set which gifts a business account accepts and whether its gift
    /// button always shows (`account.setGlobalPrivacySettings` through the
    /// connection, as TDLib sends it).
    #[pyo3(signature = (business_connection_id, show_gift_button, accepted_gift_types: "dict[str, Any]"))]
    async fn set_business_account_gift_settings(
        &self,
        business_connection_id: String,
        show_gift_button: bool,
        accepted_gift_types: Arg<AcceptedGiftTypesArg>,
    ) -> PyResult<bool> {
        let Arg(accepted) = accepted_gift_types;
        self.run(move |ctx| async move {
            ctx.invoke_as(
                Some(&business_connection_id),
                tl::functions::account::SetGlobalPrivacySettings {
                    settings: accepted.privacy_settings(show_gift_button),
                },
            )
            .await?;
            Ok(true)
        })
        .await
    }
}
