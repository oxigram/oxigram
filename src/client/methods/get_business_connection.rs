use super::*;

#[pymethods]
impl PyClient {
    /// The bot's connection to a business account, as schema
    /// `business_connection`.
    #[pyo3(signature = (business_connection_id))]
    async fn get_business_connection(&self, business_connection_id: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let updates = ctx
                .invoke(&tl::functions::account::GetBotBusinessConnection {
                    connection_id: business_connection_id,
                })
                .await?;
            ctx.ingest_updates(&updates).await;
            business_connection_from_updates(&updates)
                .map(Schema::from)
                .ok_or_else(|| err_payload("other", "the reply carried no business connection"))
        })
        .await
    }
}
