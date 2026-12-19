use super::*;

#[pymethods]
impl PyClient {
    /// Set the photo (or animated video) of a group or channel. `photo` is a
    /// local path, bytes or a photo file_id; `video` a local path or bytes.
    /// A user raises `ValueError`.
    #[pyo3(signature = (chat_id, photo = None, video = None, video_start_ts = None))]
    async fn set_chat_photo(
        &self,
        chat_id: i64,
        photo: Option<Py<PyAny>>,
        video: Option<Py<PyAny>>,
        video_start_ts: Option<f64>,
    ) -> PyResult<()> {
        let photo = MediaInput::classify_opt(photo, "photo")?;
        let video = MediaInput::classify_opt(video, "video")?;
        self.run(move |ctx| async move {
            let peer_ref = ctx.group_ref(chat_id).await?;
            let input = match photo {
                Some(MediaInput::FileId(file_id)) => {
                    let (id, access_hash, file_reference) =
                        unpack_file_id_of_type(&file_id, FILE_TYPE_PHOTO)?;
                    tl::enums::InputChatPhoto::Photo(tl::types::InputChatPhoto {
                        id: tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                            id,
                            access_hash,
                            file_reference,
                        }),
                    })
                }
                photo => {
                    let file = match photo {
                        Some(photo) => Some(
                            upload_local(&ctx.client, photo, "photo.jpg", "photo", None).await?,
                        ),
                        None => None,
                    };
                    let video = match video {
                        Some(video) => Some(
                            upload_local(&ctx.client, video, "video.mp4", "video", None).await?,
                        ),
                        None => None,
                    };
                    tl::enums::InputChatPhoto::InputChatUploadedPhoto(
                        tl::types::InputChatUploadedPhoto {
                            file,
                            video,
                            video_start_ts,
                            video_emoji_markup: None,
                        },
                    )
                }
            };
            if peer_ref.id.kind() == PeerKind::Chat {
                ctx.invoke_updates(&tl::functions::messages::EditChatPhoto {
                    chat_id: peer_ref.into(),
                    photo: input,
                })
                .await?;
            } else {
                ctx.invoke_updates(&tl::functions::channels::EditPhoto {
                    channel: peer_ref.into(),
                    photo: input,
                })
                .await?;
            }
            Ok(())
        })
        .await
    }
}
