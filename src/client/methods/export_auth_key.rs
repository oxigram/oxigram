use super::*;

#[pymethods]
impl PyClient {
    /// The home DC and its permanent auth key, for exporting the session;
    /// `None` before the session has a key.
    fn export_auth_key<'py>(
        &self,
        py: Python<'py>,
    ) -> PyResult<Option<(i32, Bound<'py, PyBytes>)>> {
        let dc_id = self
            .session
            .home_dc_id()
            .map_err(|e| to_py_err(err_payload("session", e.to_string())))?;
        let option = self
            .session
            .dc_option(dc_id)
            .map_err(|e| to_py_err(err_payload("session", e.to_string())))?;
        Ok(option
            .and_then(|option| option.auth_key)
            .map(|key| (dc_id, PyBytes::new(py, &key))))
    }
}
