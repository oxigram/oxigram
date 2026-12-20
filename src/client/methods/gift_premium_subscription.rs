use super::*;

#[pymethods]
impl PyClient {
    /// Gift a user Telegram Premium for `month_count` months, paid with
    /// `star_count` Telegram Stars (`inputInvoicePremiumGiftStars` through
    /// `payments.getPaymentForm` and `payments.sendStarsForm`); a price above
    /// `star_count` is refused. `text` with `entities` goes along with it.
    #[pyo3(signature = (user_id, month_count, star_count, text = None, entities: "list[dict[str, Any]] | None" = None))]
    async fn gift_premium_subscription(
        &self,
        user_id: i64,
        month_count: i32,
        star_count: i64,
        text: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
    ) -> PyResult<()> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let user: tl::enums::InputUser = ctx.peer_ref(user_id).await?.into();
            let entities = resolve_mention_entities(&ctx.session, entities).await;
            let invoice = |message| {
                tl::enums::InputInvoice::PremiumGiftStars(tl::types::InputInvoicePremiumGiftStars {
                    user_id: user.clone(),
                    months: month_count,
                    message,
                })
            };
            // as TDLib: the text goes with the payment only
            let message = text_with_entities(text, entities);
            ctx.pay_with_stars(None, invoice(None), invoice(message), Some(star_count))
                .await?;
            Ok(())
        })
        .await
    }
}
