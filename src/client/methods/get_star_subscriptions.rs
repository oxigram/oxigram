use super::*;

#[pymethods]
impl PyClient {
    /// A page of the account's Telegram Stars subscriptions, from `offset`,
    /// as schema `star_subscriptions`; `expiring_only` keeps those the
    /// balance can't renew (`payments.getStarsSubscriptions`).
    #[pyo3(signature = (offset = String::new(), expiring_only = false))]
    async fn get_star_subscriptions(
        &self,
        offset: String,
        expiring_only: bool,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let status = ctx
                .invoke(&tl::functions::payments::GetStarsSubscriptions {
                    missing_balance: expiring_only,
                    peer: tl::enums::InputPeer::PeerSelf,
                    offset,
                })
                .await?;
            let tl::enums::payments::StarsStatus::Status(reply) = &status;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(star_subscriptions_json(&status).into())
        })
        .await
    }
}
