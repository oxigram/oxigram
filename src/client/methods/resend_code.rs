use super::*;

#[pymethods]
impl PyClient {
    /// Ask for the login code again, the way the last reply's `next_type`
    /// said. Returns the sent code as `send_code` does.
    #[pyo3(signature = (phone_number, phone_code_hash))]
    async fn resend_code(&self, phone_number: String, phone_code_hash: String) -> PyResult<String> {
        self.run(move |ctx| async move {
            match ctx
                .invoke(&tl::functions::auth::ResendCode {
                    phone_number,
                    phone_code_hash,
                    reason: None,
                })
                .await?
            {
                tl::enums::auth::SentCode::Code(code) => Ok(sent_code_json(&code).to_string()),
                _ => Err(err_payload(
                    "other",
                    "already logged in while resending a code",
                )),
            }
        })
        .await
    }
}
