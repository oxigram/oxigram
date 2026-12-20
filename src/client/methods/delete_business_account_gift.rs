use super::*;

#[pymethods]
impl PyClient {
    /// Delete a business account's regular gift without getting Telegram
    /// Stars for it (`payments.deleteStarGift` through the connection).
    #[pyo3(signature = (business_connection_id, owned_gift_id))]
    async fn delete_business_account_gift(
        &self,
        business_connection_id: String,
        owned_gift_id: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            ctx.invoke_as(
                Some(&business_connection_id),
                tl::functions::payments::DeleteStarGift { stargift },
            )
            .await
        })
        .await
    }
}
