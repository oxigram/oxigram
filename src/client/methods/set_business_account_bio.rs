use super::*;

#[pymethods]
impl PyClient {
    /// Change a business account's bio (`account.updateProfile` through the
    /// connection); an empty one removes it.
    #[pyo3(signature = (business_connection_id, bio))]
    async fn set_business_account_bio(
        &self,
        business_connection_id: String,
        bio: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx
                .invoke_as(
                    Some(&business_connection_id),
                    tl::functions::account::UpdateProfile {
                        first_name: None,
                        last_name: None,
                        about: Some(bio),
                    },
                )
                .await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
