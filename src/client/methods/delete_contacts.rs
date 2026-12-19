use super::*;

#[pymethods]
impl PyClient {
    /// Remove users from the account's contacts. Returns the removed users
    /// as a JSON array of `user` (empty when none was a contact).
    #[pyo3(signature = (user_ids))]
    async fn delete_contacts(&self, user_ids: Vec<i64>) -> PyResult<String> {
        self.run(move |ctx| async move {
            let mut id = Vec::with_capacity(user_ids.len());
            for user_id in user_ids {
                id.push(ctx.peer_ref(user_id).await?.into());
            }
            let updates = ctx
                .invoke_updates(&tl::functions::contacts::DeleteContacts { id })
                .await?;
            let (users, _) = updates_peer_lists(&updates);
            let removed = match &updates {
                tl::enums::Updates::Updates(u) if !u.updates.is_empty() => users,
                tl::enums::Updates::Combined(u) if !u.updates.is_empty() => users,
                _ => Vec::new(),
            };
            Ok(Value::from(removed.iter().map(raw_user_json).collect::<Vec<_>>()).to_string())
        })
        .await
    }
}
