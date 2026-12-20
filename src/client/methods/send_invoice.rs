use super::*;
use crate::client::payments::InvoiceArg;
use crate::convert::MEDIA_KIND_INVOICE;

#[pymethods]
impl PyClient {
    /// Send an invoice (`inputMediaInvoice`): `invoice` carries the Bot
    /// API's `sendInvoice` fields. Returns the sent message.
    #[pyo3(signature = (chat_id, invoice: "dict[str, Any]", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None))]
    async fn send_invoice(
        &self,
        chat_id: i64,
        invoice: Arg<InvoiceArg>,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;
        let media = invoice.0.into_media();
        self.run(move |ctx| async move {
            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                MEDIA_KIND_INVOICE,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
            .map(Schema)
        })
        .await
    }
}
