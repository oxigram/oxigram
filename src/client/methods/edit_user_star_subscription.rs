use super::*;

#[pymethods]
impl PyClient {
    /// Cancel a user's subscription paid in Telegram Stars, or with
    /// `is_canceled` false take the cancellation back
    /// (`payments.botCancelStarsSubscription`).
    #[pyo3(signature = (user_id, telegram_payment_charge_id, is_canceled))]
    async fn edit_user_star_subscription(
        &self,
        user_id: i64,
        telegram_payment_charge_id: String,
        is_canceled: bool,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            let done = ctx
                .invoke(&tl::functions::payments::BotCancelStarsSubscription {
                    restore: !is_canceled,
                    user_id: user.into(),
                    charge_id: telegram_payment_charge_id,
                })
                .await?;
            Ok(done)
        })
        .await
    }
}
