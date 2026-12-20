use super::*;

#[pymethods]
impl PyClient {
    /// Remove the account's current profile photo
    /// (`photos.updateProfilePhoto` with an empty photo); the previous one,
    /// if any, becomes the current.
    async fn remove_my_profile_photo(&self) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let tl::enums::photos::Photo::Photo(reply) = ctx
                .invoke(&tl::functions::photos::UpdateProfilePhoto {
                    fallback: false,
                    bot: None,
                    id: tl::enums::InputPhoto::Empty,
                })
                .await?;
            ctx.ingest_wire(reply.users, Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
