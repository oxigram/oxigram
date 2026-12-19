use super::*;

/// A `sessions` row: DC id, API id, test-mode flag, auth key, user id and
/// bot flag.
type ExportedSession<'py> = (i32, Option<i32>, bool, Bound<'py, PyBytes>, i64, bool);

#[pymethods]
impl PyClient {
    /// The session's `sessions` row, for `export_session_string`: DC id,
    /// API id, test-mode flag, auth key, user id and bot flag, or `None`
    /// before an account signs in.
    fn export_session<'py>(&self, py: Python<'py>) -> PyResult<Option<ExportedSession<'py>>> {
        let row = self
            .session
            .row()
            .map_err(|e| to_py_err(err_payload("session", e.to_string())))?;
        let (Some(auth_key), Some(user_id), Some(is_bot)) = (row.auth_key, row.user_id, row.is_bot)
        else {
            return Ok(None);
        };
        Ok(Some((
            row.dc_id,
            row.api_id,
            row.test_mode,
            PyBytes::new(py, &auth_key),
            user_id,
            is_bot,
        )))
    }
}
