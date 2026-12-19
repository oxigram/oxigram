use super::*;

#[pymethods]
impl PyClient {
    /// Accept the terms of service a sign-up presented, by their id.
    #[pyo3(signature = (terms_of_service_id))]
    async fn accept_terms_of_service(&self, terms_of_service_id: String) -> PyResult<bool> {
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::help::AcceptTermsOfService {
                id: tl::enums::DataJson::Json(tl::types::DataJson {
                    data: terms_of_service_id,
                }),
            })
            .await
        })
        .await
    }
}
