use super::*;

#[pymethods]
impl PyClient {
    /// Delete the account's profile photos by their photo file ids.
    #[pyo3(signature = (photo_ids))]
    async fn delete_profile_photos(&self, photo_ids: Vec<String>) -> PyResult<bool> {
        let photos = photo_ids
            .iter()
            .map(|file_id| {
                let (id, access_hash, file_reference) =
                    unpack_file_id_of_type(file_id, FILE_TYPE_PHOTO)?;
                Ok(tl::enums::InputPhoto::Photo(tl::types::InputPhoto {
                    id,
                    access_hash,
                    file_reference,
                }))
            })
            .collect::<Result<Vec<_>, Value>>()
            .map_err(to_py_err)?;
        self.run(move |ctx| async move {
            let deleted = ctx
                .invoke(&tl::functions::photos::DeletePhotos { id: photos })
                .await?;
            Ok(!deleted.is_empty())
        })
        .await
    }
}
