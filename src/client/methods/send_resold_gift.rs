use super::*;

#[pymethods]
impl PyClient {
    /// Buy the unique gift named `name` from its seller for the chat
    /// `new_owner_chat_id`, paying up to `star_count` Telegram Stars
    /// (`inputInvoiceStarGiftResale`).
    #[pyo3(signature = (name, new_owner_chat_id, star_count = None))]
    async fn send_resold_gift(
        &self,
        name: String,
        new_owner_chat_id: i64,
        star_count: Option<i64>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let to_id = ctx.peer_ref(new_owner_chat_id).await?.into();
            let invoice =
                tl::enums::InputInvoice::StarGiftResale(tl::types::InputInvoiceStarGiftResale {
                    ton: false,
                    show_name: false,
                    slug: name,
                    to_id,
                    message: None,
                });
            ctx.pay_with_stars(None, invoice.clone(), invoice, star_count)
                .await?;
            Ok(true)
        })
        .await
    }
}
