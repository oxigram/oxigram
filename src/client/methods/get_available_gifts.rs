use super::*;

#[pymethods]
impl PyClient {
    /// The regular gifts that can be sent now (`payments.getStarGifts`), as
    /// schema `gifts`.
    async fn get_available_gifts(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let gifts = ctx
                .invoke(&tl::functions::payments::GetStarGifts { hash: 0 })
                .await?;
            if let tl::enums::payments::StarGifts::Gifts(list) = &gifts {
                ctx.ingest_wire(list.users.clone(), list.chats.clone())
                    .await;
            }
            let now = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |elapsed| elapsed.as_secs() as i32);
            Ok(available_gifts_json(&gifts, now).into())
        })
        .await
    }
}
