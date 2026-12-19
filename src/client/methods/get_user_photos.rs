use super::*;

#[pymethods]
impl PyClient {
    /// One page of a user's profile photos as `{"count", "photos"}` JSON,
    /// newest first, skipping `offset`.
    #[pyo3(signature = (user_id, offset = 0, limit = 100))]
    async fn get_user_photos(&self, user_id: i64, offset: i32, limit: i32) -> PyResult<String> {
        self.run(move |ctx| async move {
            let user_ref = ctx.peer_ref(user_id).await?;
            let reply = ctx
                .invoke(&tl::functions::photos::GetUserPhotos {
                    user_id: user_ref.into(),
                    offset,
                    max_id: 0,
                    limit,
                })
                .await?;
            let (count, photos, users) = match reply {
                tl::enums::photos::Photos::Photos(p) => (p.photos.len() as i32, p.photos, p.users),
                tl::enums::photos::Photos::Slice(p) => (p.count, p.photos, p.users),
            };
            ctx.ingest_wire(users, Vec::new()).await;
            let photos: Vec<Value> = photos
                .iter()
                .filter_map(|photo| match photo {
                    tl::enums::Photo::Photo(photo) => photo_json_from_photo(photo, None),
                    tl::enums::Photo::Empty(_) => None,
                })
                .collect();
            Ok(json!({"count": count, "photos": photos}).to_string())
        })
        .await
    }
}
