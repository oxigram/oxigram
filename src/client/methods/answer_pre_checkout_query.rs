use super::*;

#[pymethods]
impl PyClient {
    /// Confirm (`ok`) or refuse a pre-checkout query; a refusal carries the
    /// error to show the user.
    #[pyo3(signature = (query_id, ok, error_message = None))]
    async fn answer_pre_checkout_query(
        &self,
        query_id: i64,
        ok: bool,
        error_message: Option<String>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::SetBotPrecheckoutResults {
                success: ok,
                query_id,
                error: if ok { None } else { error_message },
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
