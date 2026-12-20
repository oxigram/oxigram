use super::*;

#[pymethods]
impl PyClient {
    /// Remove a business account's current profile photo, or with
    /// `is_public` its public one (`photos.updateProfilePhoto` with an empty
    /// photo, through the connection).
    #[pyo3(signature = (business_connection_id, is_public = false))]
    async fn remove_business_account_profile_photo(
        &self,
        business_connection_id: String,
        is_public: bool,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let tl::enums::photos::Photo::Photo(reply) = ctx
                .invoke_as(
                    Some(&business_connection_id),
                    tl::functions::photos::UpdateProfilePhoto {
                        fallback: is_public,
                        bot: None,
                        id: tl::enums::InputPhoto::Empty,
                    },
                )
                .await?;
            ctx.ingest_wire(reply.users, Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
