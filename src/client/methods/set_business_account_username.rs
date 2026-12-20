use super::*;

#[pymethods]
impl PyClient {
    /// Change a business account's username (`account.updateUsername`
    /// through the connection); an empty one removes it.
    #[pyo3(signature = (business_connection_id, username))]
    async fn set_business_account_username(
        &self,
        business_connection_id: String,
        username: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx
                .invoke_as(
                    Some(&business_connection_id),
                    tl::functions::account::UpdateUsername { username },
                )
                .await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
