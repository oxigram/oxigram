use super::*;

#[pymethods]
impl PyClient {
    /// A unique gift by its name (`payments.getUniqueStarGift`), as schema
    /// `unique_gift`.
    #[pyo3(signature = (name))]
    async fn get_unique_gift(&self, name: String) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::payments::GetUniqueStarGift { slug: name })
                .await?;
            let tl::enums::payments::UniqueStarGift::Gift(gift) = &reply;
            ctx.ingest_wire(gift.users.clone(), gift.chats.clone())
                .await;
            unique_star_gift_json(&reply)
                .map(Schema)
                .ok_or_else(|| err_payload("other", "the gift isn't unique"))
        })
        .await
    }
}
