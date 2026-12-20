use super::*;

#[pymethods]
impl PyClient {
    /// Refund a successful payment in Telegram Stars
    /// (`payments.refundStarsCharge`).
    #[pyo3(signature = (user_id, telegram_payment_charge_id))]
    async fn refund_star_payment(
        &self,
        user_id: i64,
        telegram_payment_charge_id: String,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let user = ctx.peer_ref(user_id).await?;
            ctx.invoke_updates(&tl::functions::payments::RefundStarsCharge {
                user_id: user.into(),
                charge_id: telegram_payment_charge_id,
            })
            .await?;
            Ok(())
        })
        .await
    }
}
