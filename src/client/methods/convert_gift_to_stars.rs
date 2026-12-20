use super::*;

#[pymethods]
impl PyClient {
    /// Convert a business account's regular gift to Telegram Stars
    /// (`payments.convertStarGift` through the connection).
    #[pyo3(signature = (business_connection_id, owned_gift_id))]
    async fn convert_gift_to_stars(
        &self,
        business_connection_id: String,
        owned_gift_id: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            ctx.invoke_as(
                Some(&business_connection_id),
                tl::functions::payments::ConvertStarGift { stargift },
            )
            .await
        })
        .await
    }
}
