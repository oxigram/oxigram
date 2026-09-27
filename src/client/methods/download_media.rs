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
        let client = self.client.clone();
        let handle = runtime().handle().clone();
        let result: CoreResult<DownloadOutcome> = handle
            .spawn(async move {
                let downloadable = download_location(&file_id)?;
                match file_path {
                    Some(path) => {
                        client
                            .download_media(&downloadable, &path)
                            .await
                            .map_err(|e| invocation_payload(&e))?;
                        Ok(DownloadOutcome::Path(path))
                    }
                    None => {
                        let mut file = Vec::new();
                        let mut download = client.iter_download(&downloadable);
                        while let Some(chunk) =
                            download.next().await.map_err(|e| invocation_payload(&e))?
                        {
                            file.extend(chunk);
                        }
                        Ok(DownloadOutcome::Bytes(file))
                    }
                }
            })
            .await
            .map_err(native_task_panic)?;

        match result {
            Ok(DownloadOutcome::Path(path)) => Ok(Python::attach(|py| {
                PyString::new(py, &path).into_any().unbind()
            })),
            Ok(DownloadOutcome::Bytes(data)) => Ok(Python::attach(|py| {
                PyBytes::new(py, &data).into_any().unbind()
            })),
            Err(payload) => Err(to_py_err(payload)),
        }
    }
}
