use super::*;

#[pymethods]
impl PyClient {
    /// Set the business's opening hours, or with `None` remove them
    /// (`account.updateBusinessWorkHours`).
    #[pyo3(signature = (opening_hours: "dict[str, Any] | None" = None))]
    async fn set_business_opening_hours(
        &self,
        opening_hours: Option<Arg<OpeningHoursArg>>,
    ) -> PyResult<bool> {
        let business_work_hours = opening_hours.map(|Arg(hours)| hours.work_hours());
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::account::UpdateBusinessWorkHours {
                business_work_hours,
            })
            .await
        })
        .await
    }
}
