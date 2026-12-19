use super::*;

#[pymethods]
impl PyClient {
    /// Set the account's username (an empty one removes it).
    #[pyo3(signature = (username))]
    async fn set_username(&self, username: String) -> PyResult<()> {
        self.run(move |ctx| async move {
            let user = ctx
                .invoke(&tl::functions::account::UpdateUsername { username })
                .await?;
            ctx.ingest_wire(vec![user], Vec::new()).await;
            Ok(())
        })
        .await
    }
}
