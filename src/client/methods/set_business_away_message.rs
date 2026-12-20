use super::*;

#[pymethods]
impl PyClient {
    /// Set the away message the business answers with while away, or with
    /// `None` turn it off (`account.updateBusinessAwayMessage`).
    #[pyo3(signature = (settings: "dict[str, Any] | None" = None))]
    async fn set_business_away_message(
        &self,
        settings: Option<Arg<AwayMessageArg>>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let message = match settings {
                Some(Arg(settings)) => Some(settings.input(&ctx).await?),
                None => None,
            };
            ctx.invoke(&tl::functions::account::UpdateBusinessAwayMessage { message })
                .await
        })
        .await
    }
}
