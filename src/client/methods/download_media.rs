//! `PyClient::download_media` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Download the media a file_id points at (Pyrogram's
    /// `download_media` surface): with `file_path` the bytes are streamed
    /// to that file (grammers' concurrent writer for big files) and the
    /// path is returned as a `str`; without it the bytes come back as
    /// `bytes` (Pyrogram's `in_memory=True`). Chunked/streaming downloads
    /// go through `download_chunk`.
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
