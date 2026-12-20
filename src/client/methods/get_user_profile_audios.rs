use super::*;

#[pymethods]
impl PyClient {
    /// One page of the audios on a user's profile (`users.getSavedMusic`)
    /// as `{"total_count", "audios"}`, skipping `offset`.
    #[pyo3(signature = (user_id, offset = 0, limit = 100))]
    async fn get_user_profile_audios(
        &self,
        user_id: i64,
        offset: i32,
        limit: i32,
    ) -> PyResult<Schema> {
        self.run(move |ctx| async move {
            let user_ref = ctx.peer_ref(user_id).await?;
            let reply = ctx
                .invoke(&tl::functions::users::GetSavedMusic {
                    id: user_ref.into(),
                    offset,
                    limit,
                    hash: 0,
                })
                .await?;
            Ok(profile_audios_json(&reply).into())
        })
        .await
    }
}
