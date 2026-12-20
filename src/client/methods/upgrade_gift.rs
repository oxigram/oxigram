use super::*;

#[pymethods]
impl PyClient {
    /// Upgrade a regular gift to a unique one, a business account's through
    /// the connection (else the account's own): for free when its upgrade was prepaid
    /// (`payments.upgradeStarGift`), else paying up to `star_count` Telegram
    /// Stars from the account (`inputInvoiceStarGiftUpgrade`).
    /// `keep_original_details` keeps the gift's text, sender and receiver.
    #[pyo3(signature = (business_connection_id, owned_gift_id, keep_original_details = false, star_count = None))]
    async fn upgrade_gift(
        &self,
        business_connection_id: Option<String>,
        owned_gift_id: String,
        keep_original_details: bool,
        star_count: Option<i64>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            match star_count.filter(|&stars| stars > 0) {
                None => {
                    let updates = ctx
                        .invoke_as(
                            business,
                            tl::functions::payments::UpgradeStarGift {
                                keep_original_details,
                                stargift,
                            },
                        )
                        .await?;
                    ctx.ingest_updates(&updates).await;
                }
                Some(stars) => {
                    let invoice = tl::enums::InputInvoice::StarGiftUpgrade(
                        tl::types::InputInvoiceStarGiftUpgrade {
                            keep_original_details,
                            stargift,
                        },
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
