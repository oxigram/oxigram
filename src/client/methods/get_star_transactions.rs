use super::*;
use crate::convert::star_transactions_json;

#[pymethods]
impl PyClient {
    /// A page of the account's Telegram Stars transactions, newest first
    /// (`payments.getStarsTransactions`), as schema `star_transactions`:
    /// `offset` is the previous page's `next_offset` (empty for the first).
    #[pyo3(signature = (offset, limit))]
    async fn get_star_transactions(&self, offset: String, limit: i32) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let status = ctx
                .invoke(&tl::functions::payments::GetStarsTransactions {
                    inbound: false,
                    outbound: false,
                    ascending: false,
                    ton: false,
                    subscription_id: None,
                    peer: tl::enums::InputPeer::PeerSelf,
                    offset,
                    limit,
                })
                .await?;
            let tl::enums::payments::StarsStatus::Status(reply) = &status;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(star_transactions_json(&status).into())
        })
        .await
    }
}
