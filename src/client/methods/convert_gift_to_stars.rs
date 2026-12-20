use super::*;

#[pymethods]
impl PyClient {
    /// Convert a regular gift to Telegram Stars (`payments.convertStarGift`):
    /// a business account's through the connection, else the account's own.
    #[pyo3(signature = (business_connection_id, owned_gift_id))]
    async fn convert_gift_to_stars(
        &self,
        business_connection_id: Option<String>,
        owned_gift_id: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            ctx.invoke_as(
                business_connection_id.as_deref(),
                tl::functions::payments::ConvertStarGift { stargift },
            )
            .await
        })
        .await
    }
}
