use super::*;

#[pymethods]
impl PyClient {
    /// Set the account's birthday (the year is optional), or with no `day`
    /// remove it (`account.updateBirthday`).
    #[pyo3(signature = (day = None, month = None, year = None))]
    async fn set_birthdate(
        &self,
        day: Option<i32>,
        month: Option<i32>,
        year: Option<i32>,
    ) -> PyResult<bool> {
        self.run(move |ctx| async move {
            let birthday = match (day, month) {
                (Some(day), Some(month)) => {
                    Some(tl::enums::Birthday::Birthday(tl::types::Birthday {
                        day,
                        month,
                        year,
                    }))
                }
                _ => None,
            };
            ctx.invoke(&tl::functions::account::UpdateBirthday { birthday })
                .await
        })
        .await
    }
}
