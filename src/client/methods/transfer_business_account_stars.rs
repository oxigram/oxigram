use super::*;

#[pymethods]
impl PyClient {
    /// Move `star_count` Telegram Stars from a business account to the bot
    /// (`inputInvoiceBusinessBotTransferStars` through the connection's
    /// payment form).
    #[pyo3(signature = (business_connection_id, star_count))]
    async fn transfer_business_account_stars(
        &self,
        business_connection_id: String,
        star_count: i64,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let invoice = tl::enums::InputInvoice::BusinessBotTransferStars(
                tl::types::InputInvoiceBusinessBotTransferStars {
                    bot: tl::enums::InputUser::UserSelf,
                    stars: star_count,
                },
            );
            ctx.pay_with_stars(
                Some(&business_connection_id),
                invoice.clone(),
                invoice,
                Some(star_count),
            )
            .await?;
            Ok(true)
        })
        .await
    }
}
