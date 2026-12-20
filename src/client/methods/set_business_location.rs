use super::*;

#[pymethods]
impl PyClient {
    /// Set the business's address, optionally with its point on the map,
    /// or with no `address` remove it (`account.updateBusinessLocation`).
    #[pyo3(signature = (address = None, latitude = None, longitude = None))]
    async fn set_business_location(
        &self,
        address: Option<String>,
        latitude: Option<f64>,
        longitude: Option<f64>,
    ) -> PyResult<bool> {
        let geo_point = match (&address, latitude, longitude) {
            (Some(_), Some(latitude), Some(longitude)) => {
                Some(input_geo_point(latitude, longitude, None))
            }
            _ => None,
        };
        self.run(move |ctx| async move {
            ctx.invoke(&tl::functions::account::UpdateBusinessLocation { geo_point, address })
                .await
        })
        .await
    }
}
