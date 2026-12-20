use super::*;

#[pymethods]
impl PyClient {
    /// Show (`is_saved`) or hide a gift on its owner's profile
    /// (`payments.saveStarGift`).
    async fn save_gift(&self, owned_gift_id: String, is_saved: bool) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let stargift = ctx.input_saved_gift(&owned_gift_id).await?;
            ctx.invoke(&tl::functions::payments::SaveStarGift {
                unsave: !is_saved,
                stargift,
            })
            .await
        })
        .await
    }
}
