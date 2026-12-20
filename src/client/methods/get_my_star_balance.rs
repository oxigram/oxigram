use super::*;
use crate::convert::star_amount_json;

#[pymethods]
impl PyClient {
    /// The account's balance in Telegram Stars (`payments.getStarsStatus`),
    /// as schema `star_amount`.
    async fn get_my_star_balance(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let tl::enums::payments::StarsStatus::Status(status) = ctx
                .invoke(&tl::functions::payments::GetStarsStatus {
                    ton: false,
                    peer: tl::enums::InputPeer::PeerSelf,
                })
                .await?;
            star_amount_json(&status.balance)
                .map(Schema)
                .ok_or_else(|| err_payload("other", "Telegram answered with a balance in TON"))
        })
        .await
    }
}
