use super::*;

#[pymethods]
impl PyClient {
    /// Set the greeting message the business sends to new or returning
    /// chats, or with `None` turn it off
    /// (`account.updateBusinessGreetingMessage`).
    #[pyo3(signature = (settings: "dict[str, Any] | None" = None))]
    async fn set_business_greeting_message(
        &self,
        settings: Option<Arg<GreetingMessageArg>>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let message = match settings {
                Some(Arg(settings)) => Some(settings.input(&ctx).await?),
                None => None,
            };
            ctx.invoke(&tl::functions::account::UpdateBusinessGreetingMessage { message })
                .await
        })
        .await
    }
}
