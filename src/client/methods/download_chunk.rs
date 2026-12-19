//! `PyClient::download_chunk` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// One chunk of a file_id's media, for streaming downloads
    /// (`Client.get_file`). `chunk_offset` counts `chunk_size` chunks from
    /// the start; MTProto requires the size to be a power of two between
    /// 4 KiB and 512 KiB, and anything else is an error.
    #[pyo3(signature = (file_id, chunk_offset = 0, chunk_size = 524288))]
    async fn download_chunk(
        &self,
        file_id: String,
        chunk_offset: i32,
        chunk_size: i32,
    ) -> PyResult<Py<PyAny>> {
        const MIN_CHUNK: i32 = 4 * 1024;
        const MAX_CHUNK: i32 = 512 * 1024;
        if !(MIN_CHUNK..=MAX_CHUNK).contains(&chunk_size) || chunk_size.count_ones() != 1 {
            return Err(config_err(format!(
                "chunk_size must be a power of two between 4096 and 524288, not {chunk_size}"
            )));
        }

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
