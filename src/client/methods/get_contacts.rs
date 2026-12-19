use super::*;

#[pymethods]
impl PyClient {
    /// The account's contacts as a JSON array of `user`.
    async fn get_contacts(&self) -> PyResult<String> {
        self.run(move |ctx| async move {
            let users = match ctx
                .invoke(&tl::functions::contacts::GetContacts { hash: 0 })
                .await?
            {
                tl::enums::contacts::Contacts::Contacts(c) => c.users,
                tl::enums::contacts::Contacts::NotModified => Vec::new(),
            };
            let values: Vec<Value> = users.iter().map(raw_user_json).collect();
            ctx.ingest_wire(users, Vec::new()).await;
            Ok(Value::from(values).to_string())
        })
        .await
    }
}
