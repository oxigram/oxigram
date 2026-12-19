use super::*;

#[pymethods]
impl PyClient {
    /// Add a user to the account's contacts under a name. Returns the user
    /// as `user` JSON.
    #[pyo3(signature = (user_id, first_name, last_name = String::new(), phone_number = String::new(), share_phone_number = false))]
    async fn add_contact(
        &self,
        user_id: i64,
        first_name: String,
        last_name: String,
        phone_number: String,
        share_phone_number: bool,
    ) -> PyResult<String> {
        self.run(move |ctx| async move {
            let user_ref = ctx.peer_ref(user_id).await?;
            let updates = ctx
                .invoke_updates(&tl::functions::contacts::AddContact {
                    add_phone_privacy_exception: share_phone_number,
                    id: user_ref.into(),
                    first_name,
                    last_name,
                    phone: phone_number,
                    note: None,
                })
                .await?;
            let (users, _) = updates_peer_lists(&updates);
            users
                .first()
                .map(|user| raw_user_json(user).to_string())
                .ok_or_else(|| err_payload("other", "the reply carried no user"))
        })
        .await
    }
}
