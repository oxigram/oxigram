use super::*;

#[pymethods]
impl PyClient {
    /// Answer a query from a widget (in a message, a shared widget or the
    /// bot's profile widget) with `data` for the widget
    /// (`messages.setBotWidgetQueryAnswer`).
    #[pyo3(signature = (query_id, data = None))]
    async fn answer_widget_query(&self, query_id: i64, data: Option<String>) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::messages::SetBotWidgetQueryAnswer {
                query_id,
                result: data,
            })
            .await?;
            Ok(true)
        })
        .await
    }
}
