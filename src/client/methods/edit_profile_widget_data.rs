use super::*;

#[pymethods]
impl PyClient {
    /// Replace the public data of the bot's own profile widget, cached by
    /// clients for `cache_time` seconds (`bots.editProfileWidgetData`).
    #[pyo3(signature = (public_data, cache_time = None))]
    async fn edit_profile_widget_data(
        &self,
        public_data: String,
        cache_time: Option<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::bots::EditProfileWidgetData {
                cache_time,
                public_data,
            })
            .await
        })
        .await
    }
}
