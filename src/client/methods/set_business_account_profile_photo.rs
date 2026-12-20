use super::*;

#[pymethods]
impl PyClient {
    /// Upload a business account's new profile photo, or with `video` an
    /// animated one whose frame at `main_frame_timestamp` seconds is the
    /// still (`photos.uploadProfilePhoto` for the account's user, as TDLib
    /// sends it). `is_public` sets the photo shown to those the main one is
    /// hidden from. Each is a local path or bytes.
    #[pyo3(signature = (business_connection_id, photo = None, video = None, main_frame_timestamp = None, is_public = false))]
    async fn set_business_account_profile_photo(
        &self,
        business_connection_id: String,
        photo: Option<Py<PyAny>>,
        video: Option<Py<PyAny>>,
        main_frame_timestamp: Option<f64>,
        is_public: bool,
    ) -> PyResult<bool> {
        let photo = MediaInput::classify_opt(photo, "photo")?;
        let video = MediaInput::classify_opt(video, "animation")?;
        self.run(move |ctx| async move {
            let owner = ctx.business_owner(&business_connection_id).await?;
            let file = match photo {
                Some(photo) => {
                    Some(upload_local(&ctx.client, photo, "photo.jpg", "photo", None).await?)
                }
                None => None,
            };
            let video = match video {
                Some(video) => {
                    Some(upload_local(&ctx.client, video, "video.mp4", "animation", None).await?)
                }
                None => None,
            };
            let tl::enums::photos::Photo::Photo(reply) = ctx
                .invoke(&tl::functions::photos::UploadProfilePhoto {
                    fallback: is_public,
                    bot: Some(owner.into()),
                    video_start_ts: main_frame_timestamp.filter(|_| video.is_some()),
                    file,
                    video,
                    video_emoji_markup: None,
                })
                .await?;
            ctx.ingest_wire(reply.users, Vec::new()).await;
            Ok(true)
        })
        .await
    }
}
