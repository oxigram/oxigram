use super::*;

#[pymethods]
impl PyClient {
    /// Replace the public data of a shared widget the bot created, cached
    /// by clients for `cache_time` seconds (`messages.editWidgetData`).
    #[pyo3(signature = (widget_id, public_data, cache_time = None))]
    async fn edit_widget_data(
        &self,
        widget_id: i64,
        public_data: String,
        cache_time: Option<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::EditWidgetData {
                widget_id,
                public_data,
                cache_time,
            })
            .await
        })
        .await
    }
}
