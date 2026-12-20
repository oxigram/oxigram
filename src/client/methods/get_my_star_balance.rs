use super::*;
use crate::convert::star_amount_json;

#[pymethods]
impl PyClient {
    /// The account's balance in Telegram Stars (`payments.getStarsStatus`),
    /// as schema `star_amount`; with `business_connection_id`, the business
    /// account's, read through the connection.
    #[pyo3(signature = (business_connection_id = None))]
    async fn get_my_star_balance(
        &self,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let peer = match business {
                Some(connection_id) => ctx.business_owner(connection_id).await?.into(),
                None => tl::enums::InputPeer::PeerSelf,
            };
            let tl::enums::payments::StarsStatus::Status(status) = ctx
                .invoke_as(
                    business,
                    tl::functions::payments::GetStarsStatus { ton: false, peer },
                )
                .await?;
            star_amount_json(&status.balance)
                .map(Schema)
                .ok_or_else(|| err_payload("other", "Telegram answered with a balance in TON"))
        })
        .await
    }
}
