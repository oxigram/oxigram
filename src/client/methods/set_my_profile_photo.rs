use super::*;

#[pymethods]
impl PyClient {
    /// Upload the bot's own new profile photo, or with `video` an animated
    /// one whose frame at `main_frame_timestamp` seconds is the still
    /// (`photos.uploadProfilePhoto`). Each is a local path or bytes.
    #[pyo3(signature = (photo = None, video = None, main_frame_timestamp = None))]
    async fn set_my_profile_photo(
        &self,
        photo: Option<Py<PyAny>>,
        video: Option<Py<PyAny>>,
        main_frame_timestamp: Option<f64>,
    ) -> PyResult<bool> {
        let photo = MediaInput::classify_opt(photo, "photo")?;
        let video = MediaInput::classify_opt(video, "animation")?;
        self.run(move |ctx| async move {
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
                    fallback: false,
                    bot: None,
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
