use super::*;

#[pymethods]
impl PyClient {
    /// Send a point on the map. Returns the sent message.
    #[pyo3(signature = (chat_id, latitude, longitude, send_options = None, reply_markup_json = None))]
    async fn send_location(
        &self,
        chat_id: i64,
        latitude: f64,
        longitude: f64,
        send_options: Option<String>,
        reply_markup_json: Option<String>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options.as_deref())?;
        let reply_markup = reply_markup_from_json(reply_markup_json.as_deref())?;

        self.run(move |ctx| async move {
            let media = tl::enums::InputMedia::GeoPoint(tl::types::InputMediaGeoPoint {
                geo_point: tl::enums::InputGeoPoint::Point(tl::types::InputGeoPoint {
                    lat: latitude,
                    long: longitude,
                    accuracy_radius: None,
                }),
            });

            send_media_and_echo(
                &ctx,
                chat_id,
                media,
                crate::convert::MEDIA_KIND_LOCATION,
                Caption::default(),
                options,
                reply_markup,
            )
            .await
        })
        .await
        .map(Schema)
    }
}
