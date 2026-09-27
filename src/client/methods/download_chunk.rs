//! `PyClient::download_chunk` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// One chunk of a file_id's media, for streaming downloads
    /// (`Client.get_file` in the Python layer — Pyrogram's `get_file`
    /// generator counterpart). `chunk_offset` counts 512 KiB chunks back
    /// from the start (the size MTProto wants); `chunk_size` is clamped to
    /// the same 4 KiB..512 KiB bounds.
    #[pyo3(signature = (file_id, chunk_offset = 0, chunk_size = 524288))]
    async fn download_chunk(
        &self,
        file_id: String,
        chunk_offset: i32,
        chunk_size: i32,
    ) -> PyResult<Py<PyAny>> {
        const MIN_CHUNK: i32 = 4 * 1024;
        const MAX_CHUNK: i32 = 512 * 1024;
        let chunk_size = if chunk_size < MIN_CHUNK {
            MIN_CHUNK
        } else if chunk_size > MAX_CHUNK {
            MAX_CHUNK
        } else {
            chunk_size - chunk_size % MIN_CHUNK
        };

        let client = self.client.clone();
        let handle = runtime().handle().clone();
        let result: CoreResult<Vec<u8>> = handle
            .spawn(async move {
                let downloadable = download_location(&file_id)?;
                let mut chunk = Vec::new();
                let mut download = client
                    .iter_download(&downloadable)
                    .chunk_size(chunk_size)
                    .skip_chunks(chunk_offset);
                while chunk.len() < chunk_size as usize {
                    match download.next().await.map_err(|e| invocation_payload(&e))? {
                        Some(part) => chunk.extend(part),
                        None => break,
                    }
                }
                Ok(chunk)
            })
            .await
            .map_err(native_task_panic)?;

        let bytes = result.map_err(to_py_err)?;
        Ok(Python::attach(|py| {
            PyBytes::new(py, &bytes).into_any().unbind()
        }))
    }
}
