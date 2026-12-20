use super::*;

#[pymethods]
impl PyClient {
    /// Cancel the account's Telegram Stars subscription `subscription_id`
    /// (`is_canceled`), or renew a canceled one before it ends
    /// (`payments.changeStarsSubscription`).
    async fn edit_star_subscription(
        &self,
        subscription_id: String,
        is_canceled: bool,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::payments::ChangeStarsSubscription {
                peer: tl::enums::InputPeer::PeerSelf,
                subscription_id,
                canceled: Some(is_canceled),
            })
            .await
        })
        .await
    }
}
