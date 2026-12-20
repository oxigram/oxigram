use super::*;
use crate::client::payments::InvoiceArg;

#[pymethods]
impl PyClient {
    /// Export a link to an invoice (`payments.exportInvoice`), through
    /// `business_connection_id` when given.
    #[pyo3(signature = (invoice: "dict[str, Any]", business_connection_id = None))]
    async fn create_invoice_link(
        &self,
        invoice: Arg<InvoiceArg>,
        business_connection_id: Option<String>,
    ) -> PyResult<String> {
        let invoice_media = invoice.0.into_media();
        self.run(move |ctx| async move {
            let request = tl::functions::payments::ExportInvoice { invoice_media };
            let tl::enums::payments::ExportedInvoice::Invoice(exported) = ctx
                .invoke_as(business_connection_id.as_deref(), request)
                .await?;
            Ok(exported.url)
        })
        .await
    }
}
