use super::*;

#[pymethods]
impl PyClient {
    /// Put a unique gift up for resale at `star_count` Telegram Stars, or
    /// with 0 take it off sale (`payments.updateStarGiftPrice`).
    async fn set_gift_resale_price(
        &self,
        owned_gift_id: String,
        star_count: i64,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            ctx.invoke_updates(&tl::functions::payments::UpdateStarGiftPrice {
                stargift,
                resell_amount: tl::enums::StarsAmount::Amount(tl::types::StarsAmount {
                    amount: star_count,
                    nanos: 0,
                }),
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
