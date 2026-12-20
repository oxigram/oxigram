use super::*;

#[pymethods]
impl PyClient {
    /// Send a regular gift to a user or channel, paid in Telegram Stars
    /// (`inputInvoiceStarGift` through `payments.getPaymentForm` and
    /// `payments.sendStarsForm`). `pay_for_upgrade` also pays its upgrade;
    /// `text` with `entities` goes along with it.
    #[pyo3(signature = (chat_id, gift_id, pay_for_upgrade = false, text = None, entities: "list[dict[str, Any]] | None" = None))]
    async fn send_gift(
        &self,
        chat_id: i64,
        gift_id: i64,
        pay_for_upgrade: bool,
        text: Option<String>,
        entities: Option<Arg<Vec<Entity>>>,
    ) -> PyResult<()> {
        let entities = tl_entities(entities)?;
        self.run(move |ctx| async move {
            let peer: tl::enums::InputPeer = ctx.peer_ref(chat_id).await?.into();
            let entities = resolve_mention_entities(&ctx.session, entities).await;
            let invoice = |message| {
                tl::enums::InputInvoice::StarGift(tl::types::InputInvoiceStarGift {
                    hide_name: false,
                    include_upgrade: pay_for_upgrade,
                    peer: peer.clone(),
                    gift_id,
                    message,
                })
            };
            let message = text_with_entities(text, entities);
            ctx.pay_with_stars(None, invoice(message.clone()), invoice(message), None)
                .await?;
            Ok(())
        })
        .await
    }
}
