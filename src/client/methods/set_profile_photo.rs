use super::*;

#[pymethods]
impl PyClient {
    /// Upload a new profile photo (or animated video) for the account; each
    /// is a local path or bytes.
    #[pyo3(signature = (photo = None, video = None))]
    async fn set_profile_photo(
        &self,
        photo: Option<Py<PyAny>>,
        video: Option<Py<PyAny>>,
    ) -> PyResult<bool> {
        let photo = MediaInput::classify_opt(photo, "photo")?;
        let video = MediaInput::classify_opt(video, "video")?;
        self.run(move |ctx| async move {
            let file = match photo {
                Some(photo) => {
                    Some(upload_local(&ctx.client, photo, "photo.jpg", "photo", None).await?)
                }
                None => None,
            };
            let video = match video {
                Some(video) => {
                    Some(upload_local(&ctx.client, video, "video.mp4", "video", None).await?)
                }
                None => None,
            };
            let tl::enums::photos::Photo::Photo(reply) = ctx
                .invoke(&tl::functions::photos::UploadProfilePhoto {
                    fallback: false,
                    bot: None,
                    file,
                    video,
                    video_start_ts: None,
                    video_emoji_markup: None,
                })
                .await?;
            ctx.ingest_wire(reply.users, Vec::new()).await;
            Ok(matches!(reply.photo, tl::enums::Photo::Photo(_)))
        })
        .await
    }
}
