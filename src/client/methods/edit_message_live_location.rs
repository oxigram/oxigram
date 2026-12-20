use super::*;

#[pymethods]
impl PyClient {
    /// Move a live location to a new point, `horizontal_accuracy` meters
    /// around it; `live_period`, `heading` and `proximity_alert_radius`
    /// change those, when given. `business_connection_id` edits a business
    /// account's message. Returns the edited message.
    #[pyo3(signature = (chat_id, message_id, latitude, longitude, horizontal_accuracy = None, live_period = None, heading = None, proximity_alert_radius = None, reply_markup: "dict[str, Any] | None" = None, business_connection_id = None))]
    #[allow(clippy::too_many_arguments)]
    async fn edit_message_live_location(
        &self,
        chat_id: i64,
        message_id: i32,
        latitude: f64,
        longitude: f64,
        horizontal_accuracy: Option<f64>,
        live_period: Option<i32>,
        heading: Option<i32>,
        proximity_alert_radius: Option<i32>,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        let reply_markup = tl_reply_markup(reply_markup)?;
        let live = LiveLocation {
            period: live_period,
            heading,
            proximity_alert_radius,
        };
        let media = live.media(input_geo_point(latitude, longitude, horizontal_accuracy));
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            edit_live_location(&ctx, chat_id, message_id, media, reply_markup, business)
                .await
                .map(Schema)
        })
        .await
    }
}
