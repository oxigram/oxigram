use super::*;

#[pymethods]
impl PyClient {
    /// Download the media a file_id points at. With `file_path` the file is
    /// written there and the path returned; without it the bytes are
    /// returned (Pyrogram's `in_memory=True`).
    #[pyo3(signature = (file_id, file_path = None))]
    async fn download_media(
        &self,
        file_id: String,
        file_path: Option<String>,
    ) -> PyResult<Py<PyAny>> {
        let outcome = self
            .run(move |ctx| async move {
                let downloadable = download_location(&file_id)?;
                match file_path {
                    Some(path) => {
                        ctx.client
                            .download_media(&downloadable, &path)
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        Ok(DownloadOutcome::Path(path))
                    }
                    None => {
                        let mut file = Vec::new();
                        let mut download = ctx.client.iter_download(&downloadable);
                        while let Some(chunk) =
                            download.next().await.map_err(|e| invocation_payload(&e))?
                        {
                            file.extend(chunk);
                        }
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
