use super::*;

#[pymethods]
impl PyClient {
    /// Send a point on the map, `horizontal_accuracy` meters around it.
    /// With a `live_period` (seconds) it is a live location, updated with
    /// `edit_message_live_location`; `heading` and `proximity_alert_radius`
    /// apply to live ones only. Returns the sent message.
    #[pyo3(signature = (chat_id, latitude, longitude, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, horizontal_accuracy = None, live_period = None, heading = None, proximity_alert_radius = None))]
    #[allow(clippy::too_many_arguments)]
    async fn send_location(
        &self,
        chat_id: i64,
        latitude: f64,
        longitude: f64,
        send_options: Option<Arg<SendOptionsArg>>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        horizontal_accuracy: Option<f64>,
        live_period: Option<i32>,
        heading: Option<i32>,
        proximity_alert_radius: Option<i32>,
    ) -> PyResult<Schema> {
        let options = SendOptions::new(send_options)?;
        let reply_markup = tl_reply_markup(reply_markup)?;

        self.run(move |ctx| async move {
            let geo_point = input_geo_point(latitude, longitude, horizontal_accuracy);
            let media = match live_period {
                Some(period) => LiveLocation {
                    period: Some(period),
                    heading,
                    proximity_alert_radius,
                }
                .media(geo_point),
                None => {
                    tl::enums::InputMedia::GeoPoint(tl::types::InputMediaGeoPoint { geo_point })
                }
            };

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
