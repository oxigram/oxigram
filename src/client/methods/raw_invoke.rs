use super::*;

#[pymethods]
impl PyClient {
    /// Invoke a serialized raw TL request (constructor id + params, as
    /// `pyrogram.raw` objects write it) on the home DC; returns the
    /// response's constructor id and body bytes.
    #[pyo3(signature = (request))]
    async fn raw_invoke(&self, request: Vec<u8>) -> PyResult<(u32, Vec<u8>)> {
        let handle = self.handle.clone();
        self.run(move |ctx| async move {
            if request.len() < 4 {
                return Err(err_payload(
                    "config",
                    "raw request must start with its constructor id",
                ));
            }
            let dc_id = ctx
                .session
                .home_dc_id()
                .map_err(|e| err_payload("session", e.to_string()))?;
            let response = handle
                .raw_invoke_in_dc(dc_id, request)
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
    }
}
