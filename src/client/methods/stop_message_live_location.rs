use super::*;

#[pymethods]
impl PyClient {
    /// Stop updating a live location, leaving it where it last was.
    /// `business_connection_id` stops a business account's. Returns the
    /// edited message.
    #[pyo3(signature = (chat_id, message_id, reply_markup: "dict[str, Any] | None" = None, business_connection_id = None))]
    async fn stop_message_live_location(
        &self,
        chat_id: i64,
        message_id: i32,
        reply_markup: Option<Arg<ReplyMarkupArg>>,
        business_connection_id: Option<String>,
    ) -> PyResult<Schema> {
        let reply_markup = tl_reply_markup(reply_markup)?;
        let media = tl::enums::InputMedia::GeoLive(tl::types::InputMediaGeoLive {
            stopped: true,
            geo_point: tl::enums::InputGeoPoint::Empty,
            heading: None,
            period: None,
            proximity_notification_radius: None,
        });
        self.run(move |ctx| async move {
            let business = business_connection_id.as_deref();
            edit_live_location(&ctx, chat_id, message_id, media, reply_markup, business)
                .await
                .map(Schema)
        })
        .await
    }
}
