//! `PyClient::answer_callback_query` — one file per pymethod (see `mod.rs`).

use super::*;

#[pymethods]
impl PyClient {
    /// Answer an inline callback button press.
    #[pyo3(signature = (query_id, text = None, show_alert = false, url = None, cache_time = 0))]
    async fn answer_callback_query(
        &self,
        query_id: i64,
        text: Option<String>,
        show_alert: bool,
        url: Option<String>,
        cache_time: i64,
    ) -> PyResult<()> {
        let client = self.client.clone();

        let handle = runtime().handle().clone();
        handle
            .spawn(async move {
                client
                    .invoke(&tl::functions::messages::SetBotCallbackAnswer {
                        alert: show_alert,
                        query_id,
                        message: text,
                        url,
                        cache_time: cache_time as i32,
                    })
                    .await
                    .map(|_| ())
                    .map_err(|e| invocation_payload(&e))
            })
            .await
            .map_err(native_task_panic)?
            .map_err(to_py_err)
    }
}
