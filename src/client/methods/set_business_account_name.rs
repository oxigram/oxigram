use super::*;

#[pymethods]
impl PyClient {
    /// Change a business account's first and last name
    /// (`account.updateProfile` through the connection).
    #[pyo3(signature = (business_connection_id, first_name, last_name))]
    async fn set_business_account_name(
        &self,
        business_connection_id: String,
        first_name: String,
        last_name: String,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let user = ctx
                .invoke_as(
                    Some(&business_connection_id),
                    tl::functions::account::UpdateProfile {
                        first_name: Some(first_name),
                        last_name: Some(last_name),
                        about: None,
                    },
                )
                .await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
