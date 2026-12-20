use super::*;

#[pymethods]
impl PyClient {
    /// The account's boost slots, as a list of schema `my_boost`
    /// (`premium.getMyBoosts`).
    async fn get_my_boosts(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let boosts = ctx.invoke(&tl::functions::premium::GetMyBoosts {}).await?;
            let tl::enums::premium::MyBoosts::Boosts(reply) = &boosts;
            ctx.ingest_wire(reply.users.clone(), reply.chats.clone())
                .await;
            Ok(my_boosts_json(&boosts).into())
        })
        .await
    }
}
