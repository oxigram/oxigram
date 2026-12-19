use super::*;

#[pymethods]
impl PyClient {
    /// Upload a local path or bytes and return the serialized raw
    /// `InputFile` (constructor id first) that raw requests take.
    #[pyo3(signature = (media, file_name = None))]
    async fn save_file(&self, media: Py<PyAny>, file_name: Option<String>) -> PyResult<Vec<u8>> {
        let input = MediaInput::classify(&media, "file")?;
        self.run(move |ctx| async move {
            let name = file_name.unwrap_or_else(|| "file".to_string());
            let file = upload_local(&ctx.client, input, &name, "file").await?;
            Ok(file.to_bytes())
        })
        .await
    }
}
