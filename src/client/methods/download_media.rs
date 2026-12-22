use super::*;

#[pymethods]
impl PyClient {
    /// Download the media a file_id points at. With `file_path` the file is
    /// written there and the path returned; without it the bytes are
    /// returned (Pyrogram's `in_memory=True`). `file_size` is a hint: a file
    /// it says is over 10 MiB downloads several parts at a time.
    #[pyo3(signature = (file_id, file_path = None, file_size = None))]
    async fn download_media(
        &self,
        file_id: String,
        file_path: Option<String>,
        file_size: Option<u64>,
    ) -> PyResult<Py<PyAny>> {
        let outcome = self
            .run(move |ctx| async move {
                let downloadable = ctx.downloadable(&file_id)?;
                match file_path {
                    Some(path) => {
                        let mut file = tokio::fs::File::create(&path)
                            .await
                            .map_err(|e| err_payload("io", e.to_string()))?;
                        ctx.download_to(&downloadable, file_size, &mut file).await?;
                        Ok(DownloadOutcome::Path(path))
                    }
                    None => {
                        let mut file = Vec::new();
                        ctx.download_to(&downloadable, file_size, &mut file).await?;
                        Ok(DownloadOutcome::Bytes(file))
                    }
                }
            })
            .await?;

        Ok(Python::attach(|py| match outcome {
            DownloadOutcome::Path(path) => PyString::new(py, &path).into_any().unbind(),
            DownloadOutcome::Bytes(data) => PyBytes::new(py, &data).into_any().unbind(),
        }))
    }
}
