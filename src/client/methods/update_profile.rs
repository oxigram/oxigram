use super::*;

#[pymethods]
impl PyClient {
    /// Change the account's name and bio; `None` keeps a field.
    #[pyo3(signature = (first_name = None, last_name = None, bio = None))]
    async fn update_profile(
        &self,
        first_name: Option<String>,
        last_name: Option<String>,
        bio: Option<String>,
    ) -> PyResult<()> {
        self.run(move |ctx| async move {
            let user = ctx
                .invoke(&tl::functions::account::UpdateProfile {
                    first_name,
                    last_name,
                    about: bio,
                })
                .await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(())
        })
        .await
    }
}
