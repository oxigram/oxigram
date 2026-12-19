use super::*;

#[pymethods]
impl PyClient {
    /// Create a broadcast channel, or with `megagroup` a supergroup.
    /// Returns it as `chat` JSON.
    #[pyo3(signature = (title, description, megagroup))]
    async fn create_channel(
        &self,
        title: String,
        description: String,
        megagroup: bool,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let updates = ctx
                .invoke(&tl::functions::channels::CreateChannel {
                    broadcast: !megagroup,
                    megagroup,
                    for_import: false,
                    forum: false,
                    title,
                    about: description,
                    geo_point: None,
                    address: None,
                    ttl_period: None,
                })
                .await?;
            Ok(ctx.updates_chat_json(&updates).await?.to_string())
        })
        .await
    }
}
