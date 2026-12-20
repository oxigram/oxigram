use super::*;

#[pymethods]
impl PyClient {
    /// Transfer a unique gift to another chat, a business account's through
    /// the connection (else the account's own): for free (`payments.transferStarGift`), or paying up
    /// to `star_count` Telegram Stars from the account
    /// (`inputInvoiceStarGiftTransfer`).
    #[pyo3(signature = (business_connection_id, owned_gift_id, new_owner_chat_id, star_count = None))]
    async fn transfer_gift(
        &self,
        business_connection_id: Option<String>,
        owned_gift_id: String,
        new_owner_chat_id: i64,
        star_count: Option<i64>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            let to_id: tl::enums::InputPeer = ctx.peer_ref(new_owner_chat_id).await?.into();
            match star_count.filter(|&stars| stars > 0) {
                None => {
                    let updates = ctx
                        .invoke_as(
                            business,
                            tl::functions::payments::TransferStarGift { stargift, to_id },
                        )
                        .await?;
                    ctx.ingest_updates(&updates).await;
                }
                Some(stars) => {
                    let invoice = tl::enums::InputInvoice::StarGiftTransfer(
                        tl::types::InputInvoiceStarGiftTransfer { stargift, to_id },
                    );
                    ctx.pay_with_stars(business, invoice.clone(), invoice, Some(stars))
                        .await?;
                }
            }
            Ok(true)
        })
        .await
    }
}
