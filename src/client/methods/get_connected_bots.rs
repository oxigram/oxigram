use super::*;

#[pymethods]
impl PyClient {
    /// The bots connected to the business account as a list of schema
    /// `business_connected_bot` (`account.getConnectedBots`).
    async fn get_connected_bots(&self) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let reply = ctx
                .invoke(&tl::functions::account::GetConnectedBots {})
                .await?;
            let tl::enums::account::ConnectedBots::Bots(bots) = &reply;
            ctx.ingest_wire(bots.users.clone(), Vec::new()).await;
            Ok(connected_bots_json(&reply).into())
        })
        .await
    }
}
