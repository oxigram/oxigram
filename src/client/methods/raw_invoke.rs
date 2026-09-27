//! `PyClient::raw_invoke` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// The raw-TL escape hatch (M3): invoke a pre-serialized request
    /// (constructor id + params, exactly the bytes `pyrogram.raw` objects
    /// write) on the session's home DC and return the response's
    /// constructor id and body. No retry policy, no schema — whatever the
    /// wire says, verbatim.
    #[pyo3(signature = (request))]
    async fn raw_invoke(&self, request: Vec<u8>) -> PyResult<(u32, Vec<u8>)> {
        let session = Arc::clone(&self.session);
        let handle = self.handle.clone();

        let handle_rt = runtime().handle().clone();
        let result: CoreResult<(u32, Vec<u8>)> = handle_rt
            .spawn(async move {
                if request.len() < 4 {
                    return Err(config_err_raw(
                        "raw request must start with its constructor id",
                    ));
                }
                let dc_id = session
                    .home_dc_id()
                    .map_err(|e| err_payload("session", e.to_string()))?;
                let response = handle
                    .invoke_in_dc(dc_id, request)
                    .await
                    .map_err(|e| invocation_payload(&e))?;
                if response.len() < 4 {
                    return Err(err_payload(
                        "other",
                        "raw response carried no constructor id",
                    ));
                }
                let id = u32::from_le_bytes(response[0..4].try_into().expect("checked length"));
                Ok((id, response[4..].to_vec()))
            })
            .await
            .map_err(native_task_panic)?;

        result.map_err(to_py_err)
    }
}
